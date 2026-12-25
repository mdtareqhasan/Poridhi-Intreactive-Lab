"""Import labs straight from a GitHub repository.

The admin panel pastes a repo URL (optionally a folder/subtree link, a branch or a
tag). We read the tree from the GitHub API, find every lab document (`lab.yaml`, or
a `.md`/README that becomes a lab), download the document plus the images it
references, convert the Markdown through the same importer as a local upload, store
the images as lab assets, and save each lab as one draft document.

Nothing here is executed: repo content is data, so a repo can only ever create draft
lab documents that an author still reviews and publishes.
"""

from __future__ import annotations

import base64
import io
import re
import tarfile
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import quote

import httpx
import yaml

from ..checks import registry
from ..content.importer import import_readme, slugify
from ..content.loader import SpecError, validate_spec
from ..models import LabDocument
from ..services import documents

GITHUB_API = "https://api.github.com"
GITHUB_CODELOAD = "https://codeload.github.com"
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
MAX_REPO_FILES = 4000
MAX_DOWNLOAD_FILES = 800
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_MARKDOWN_LABS = 200
MAX_DEPTH = 8
MAX_TARBALL_BYTES = 120 * 1024 * 1024


class GitHubImportError(Exception):
    """A problem the admin can act on (bad URL, repo unreachable, nothing to import)."""


@dataclass
class RepoRef:
    owner: str
    repo: str
    ref: str | None = None
    folder: str | None = None


@dataclass
class LabCandidate:
    slug: str
    kind: str  # "yaml" | "markdown"
    doc_path: str
    doc_sha: str | None
    image_paths: list[str] = field(default_factory=list)


_TREE_URL = re.compile(
    r"^https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/#?]+)(?:/tree/(?P<ref>[^/]+)(?:/(?P<folder>.*))?)?/?$"
)
_CLONE_URL = re.compile(r"^https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/#?]+?)(?:\.git)?/?$")
_SSH_URL = re.compile(r"^git@github\.com:(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?/?$")


def parse_repo_url(url: str, ref: str | None = None, folder: str | None = None) -> RepoRef:
    """Accept `owner/repo`, a repo URL, or a `/tree/<branch>/<folder>` link."""
    text = (url or "").strip()
    if not text:
        raise GitHubImportError("Enter a GitHub repository URL or owner/repo.")
    ssh = _SSH_URL.match(text)
    if ssh:
        return RepoRef(ssh.group("owner"), ssh.group("repo"), ref or None, _clean_folder(folder))
    if re.fullmatch(r"[\w.-]+/[\w.-]+", text):
        owner, repo = text.split("/", 1)
        return RepoRef(owner, repo.removesuffix(".git"), ref or None, _clean_folder(folder))
    clone = _CLONE_URL.match(text)
    if clone:
        # A repo URL with no /tree/ part: everything after owner/repo is not a folder link.
        return RepoRef(
            clone.group("owner"),
            clone.group("repo").removesuffix(".git"),
            ref or None,
            _clean_folder(folder),
        )
    tree = _TREE_URL.match(text)
    if tree:
        return RepoRef(
            tree.group("owner"),
            tree.group("repo"),
            ref or tree.group("ref") or None,
            _clean_folder(folder or tree.group("folder")),
        )
    raise GitHubImportError(
        "That does not look like a GitHub repo. Use https://github.com/<owner>/<repo> "
        "or owner/repo (a /tree/<branch>/<folder> link also works)."
    )


def _clean_folder(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = value.replace("\\", "/").strip().strip("/")
    return cleaned or None


def _default_branch(owner: str, repo: str, token: str | None = None) -> str | None:
    """Ask the API (one request) which branch is the default; None when unknown."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "puku-labs-importer"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = httpx.get(f"{GITHUB_API}/repos/{owner}/{repo}", headers=headers, timeout=10.0)
    except httpx.HTTPError:  # pragma: no cover - network failure path
        return None
    if response.status_code >= 400:
        return None
    try:
        payload = response.json()
    except ValueError:  # pragma: no cover - malformed payload
        return None
    branch = payload.get("default_branch")
    return branch if isinstance(branch, str) and branch else None


class GitHubClient:
    """Thin GitHub REST client (tree + blob reads only)."""

    def __init__(self, token: str | None = None, timeout: float = 25.0) -> None:
        self._client = httpx.Client(
            base_url=GITHUB_API,
            timeout=timeout,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "puku-labs-importer",
                **({"Authorization": f"Bearer {token}"} if token else {}),
            },
            follow_redirects=True,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "GitHubClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _get(self, path: str, params: dict[str, str] | None = None) -> httpx.Response:
        try:
            response = self._client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise GitHubImportError(f"Could not reach github.com: {exc}") from exc
        if response.status_code == 401:
            raise GitHubImportError("GitHub rejected the token (401). Check GITHUB_TOKEN.")
        if response.status_code == 403:
            if response.headers.get("x-ratelimit-remaining") == "0":
                raise GitHubImportError(
                    "GitHub rate limit reached (60 requests/hour without a token). "
                    "Set GITHUB_TOKEN in .env and try again."
                )
            raise GitHubImportError("GitHub refused the request (403) — is the repository private?")
        if response.status_code == 404:
            raise GitHubImportError(
                "Repository, branch or folder not found (404) — check the URL and its visibility."
            )
        if response.status_code >= 400:
            raise GitHubImportError(f"GitHub error {response.status_code}: {response.text[:200]}")
        return response

    def repo_meta(self, owner: str, repo: str) -> dict[str, Any]:
        return self._get(f"/repos/{owner}/{repo}").json()

    def branches(self, owner: str, repo: str) -> list[str]:
        payload = self._get(f"/repos/{owner}/{repo}/branches", params={"per_page": "100"}).json()
        return [b.get("name", "") for b in payload if isinstance(b, dict) and b.get("name")]

    def resolve_ref(self, owner: str, repo: str, ref: str | None) -> str:
        """Return a real branch/tag name; default branch when `ref` is empty."""
        if not ref:
            return str(self.repo_meta(owner, repo).get("default_branch") or "main")
        if ref in self.branches(owner, repo):
            return ref
        try:
            tag = self._client.get(f"/repos/{owner}/{repo}/git/ref/tags/{quote(ref, safe='')}")
            if tag.status_code == 200:
                return ref
        except httpx.HTTPError:
            pass
        raise GitHubImportError(f"Branch or tag {ref!r} not found in {owner}/{repo}.")

    def tree(self, owner: str, repo: str, ref: str) -> list[dict[str, Any]]:
        payload = self._get(
            f"/repos/{owner}/{repo}/git/trees/{quote(ref, safe='')}", params={"recursive": "1"}
        ).json()
        if payload.get("truncated"):
            raise GitHubImportError("That repository is too large to list in one request (tree truncated).")
        entries = [e for e in payload.get("tree", []) if e.get("type") == "blob"]
        if len(entries) > MAX_REPO_FILES:
            raise GitHubImportError(
                f"That repository has {len(entries)} files (limit {MAX_REPO_FILES}) — point at a folder instead."
            )
        return entries

    def blob(self, owner: str, repo: str, sha: str) -> bytes:
        payload = self._get(f"/repos/{owner}/{repo}/git/blobs/{sha}").json()
        if payload.get("encoding") != "base64":
            raise GitHubImportError(f"Unexpected blob encoding for {sha[:10]}")
        return base64.b64decode(payload.get("content") or "")


class TarballClient:
    """Reads a repo through its source archive instead of the REST API.

    Anonymous REST access is limited to 60 requests an hour while one import needs
    several, which is what made the panel fail with "rate limit exceeded". The
    archive from codeload is not rate limited and costs a single request, so it is
    used whenever no GITHUB_TOKEN is configured. Same interface as GitHubClient.
    """

    is_archive = True

    def __init__(self, owner: str, repo: str, ref: str, token: str | None = None, timeout: float = 120.0) -> None:
        self._owner = owner
        self._repo = repo
        self._ref = ref
        self._token = token
        self._timeout = timeout
        self._client = httpx.Client(timeout=timeout, follow_redirects=True)
        self._files: dict[str, bytes] | None = None

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "TarballClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def repo_meta(self, owner: str, repo: str) -> dict[str, Any]:
        return {"default_branch": self._ref}

    def branches(self, owner: str, repo: str) -> list[str]:
        return [self._ref]

    def resolve_ref(self, owner: str, repo: str, ref: str | None) -> str:
        return ref or self._ref

    def _load(self) -> dict[str, bytes]:
        if self._files is not None:
            return self._files
        url = f"{GITHUB_CODELOAD}/{self._owner}/{self._repo}/tar.gz/{quote(self._ref, safe='')}"
        headers = {"User-Agent": "puku-labs-importer"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        try:
            with self._client.stream("GET", url, headers=headers) as response:
                if response.status_code == 404:
                    raise GitHubImportError(
                        "Repository, branch or folder not found (404) — check the URL and its visibility."
                    )
                if response.status_code == 429:
                    raise GitHubImportError(
                        "GitHub is throttling anonymous archive downloads (429) — wait a minute and retry, "
                        "or set GITHUB_TOKEN in .env to import over the API."
                    )
                if response.status_code >= 400:
                    raise GitHubImportError(f"GitHub error {response.status_code} while downloading the archive.")
                buffer = bytearray()
                for chunk in response.iter_bytes():
                    buffer.extend(chunk)
                    if len(buffer) > MAX_TARBALL_BYTES:
                        raise GitHubImportError("That repository archive is too large to import.")
        except httpx.HTTPError as exc:  # pragma: no cover - network failure path
            raise GitHubImportError(f"Could not reach GitHub: {exc}") from exc
        self._files = self._read_archive(bytes(buffer))
        return self._files

    def _read_archive(self, payload: bytes) -> dict[str, bytes]:
        files: dict[str, bytes] = {}
        try:
            with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
                for member in archive.getmembers():
                    if not member.isfile():
                        continue
                    handle = archive.extractfile(member)
                    if handle is None:
                        continue
                    # Every path starts with "<repo>-<ref>/"; drop it so paths are repo-relative.
                    path = member.name.split("/", 1)[1] if "/" in member.name else member.name
                    if path:
                        files[path] = handle.read()
        except tarfile.TarError as exc:
            raise GitHubImportError(f"GitHub sent an archive we could not read: {exc}") from exc
        return files

    def tree(self, owner: str, repo: str, ref: str) -> list[dict[str, Any]]:
        entries = [
            {"path": path, "type": "blob", "sha": path, "size": len(data)}
            for path, data in self._load().items()
        ]
        if len(entries) > MAX_REPO_FILES:
            raise GitHubImportError(
                f"That repository has {len(entries)} files (limit {MAX_REPO_FILES}) — point at a folder instead."
            )
        return entries

    def blob(self, owner: str, repo: str, sha: str) -> bytes:
        files = self._load()
        if sha not in files:
            raise GitHubImportError(f"File {sha} was not found in the repository archive.")
        return files[sha]


# --- discovery ---------------------------------------------------------------


def _in_folder(path: str, folder: str | None) -> bool:
    return True if not folder else path == folder or path.startswith(folder + "/")


def _parent(path: str) -> str:
    return path.rsplit("/", 1)[0] if "/" in path else ""


def _name(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _is_image(path: str) -> bool:
    return path.lower().endswith(IMAGE_EXTENSIONS)


def _depth(path: str, folder: str | None) -> int:
    relative = path[len(folder) + 1 :] if folder and path.startswith(folder + "/") else path
    return relative.count("/")


def discover_labs(
    entries: list[dict[str, Any]], folder: str | None = None
) -> tuple[list[LabCandidate], list[str]]:
    """Find lab documents in the tree. A `lab.yaml` owns its folder's images."""
    folder = _clean_folder(folder)
    in_scope = [e for e in entries if _in_folder(str(e.get("path", "")), folder)]
    by_path = {str(e["path"]): e for e in in_scope}
    yaml_dirs = {_parent(p) for p in by_path if _name(p) == "lab.yaml"}
    all_images = sorted(p for p in by_path if _is_image(p))

    def images_under(directory: str) -> list[str]:
        """Images anywhere below the lab's folder (assets/, diagrams/, ...)."""
        if not directory:
            return all_images
        prefix = directory + "/"
        return [p for p in all_images if p.startswith(prefix)]

    candidates: list[LabCandidate] = []
    skipped: list[str] = []
    seen: set[str] = set()

    def add(candidate: LabCandidate) -> None:
        if candidate.slug in seen:
            skipped.append(f"{candidate.doc_path}: duplicate lab id {candidate.slug!r} skipped")
            return
        seen.add(candidate.slug)
        candidates.append(candidate)

    for path in sorted(p for p in by_path if _name(p) == "lab.yaml"):
        lab_dir = _parent(path)
        slug = slugify(_name(lab_dir) or "lab")
        add(
            LabCandidate(
                slug=slug,
                kind="yaml",
                doc_path=path,
                doc_sha=str(by_path[path].get("sha") or "") or None,
                image_paths=images_under(lab_dir),
            )
        )

    markdown_paths = sorted(
        p for p in by_path if _name(p).lower() in {"readme.md", "readme.markdown"} or p.lower().endswith((".md", ".markdown"))
    )
    # Per folder: a lab.yaml wins, otherwise one README, otherwise the loose .md files.
    folders_with_md: dict[str, list[str]] = {}
    for path in markdown_paths:
        folders_with_md.setdefault(_parent(path), []).append(path)

    picked: list[str] = []
    for directory, paths in folders_with_md.items():
        if directory in yaml_dirs:
            continue
        readme = [p for p in paths if _name(p).lower().startswith("readme")]
        if readme:
            picked.append(readme[0])
            continue
        picked.extend(paths)

    for path in picked[:MAX_MARKDOWN_LABS]:
        parent = _parent(path)
        slug = slugify(_name(parent) if parent else _name(path).rsplit(".", 1)[0])
        add(
            LabCandidate(
                slug=slug,
                kind="markdown",
                doc_path=path,
                doc_sha=str(by_path[path].get("sha") or "") or None,
                image_paths=images_under(parent),
            )
        )
    if len(picked) > MAX_MARKDOWN_LABS:
        skipped.append(f"{len(picked) - MAX_MARKDOWN_LABS} extra Markdown file(s) not imported")

    candidates.sort(key=lambda c: c.doc_path)
    return candidates, skipped


# --- image reference handling ------------------------------------------------


def _md_image_targets(markdown: str) -> list[str]:
    targets = [m.group(1) for m in re.finditer(r"!\[[^\]]*\]\(([^)\s]+)", markdown)]
    targets += [m.group(2) for m in re.finditer(r"<img[^>]+src=[\"']([^\"']+)[\"']", markdown, re.I)]
    return targets


def _yaml_image_targets(yaml_text: str) -> list[str]:
    """`image: ...` values inside a lab.yaml (block or inline form)."""
    targets: list[str] = []
    for match in re.finditer(r"(?m)^\s*image:\s*(['\"]?)([^'\"\n]+)\1\s*$", yaml_text):
        targets.append(match.group(2).strip())
    for match in re.finditer(r"\{\s*type:\s*diagram[^}]*?image:\s*(['\"]?)([^'\",}\s]+)\1", yaml_text):
        targets.append(match.group(2).strip())
    return targets


def _local_target(target: str) -> str | None:
    """Normalise a Markdown/YAML image target; absolute URLs are left alone."""
    value = target.strip().split("#", 1)[0].split("?", 1)[0]
    if not value or re.match(r"^[a-z][a-z0-9+.-]*:", value, re.I) or value.startswith("//"):
        return None
    return value.replace("\\", "/").lstrip("./")


def _resolve_image(paths: list[str], doc_path: str, target: str, folder: str | None) -> str | None:
    """Find the repo path for an image target: doc folder, folder root, then suffix."""
    value = _local_target(target)
    if not value:
        return None
    doc_dir = _parent(doc_path)
    candidates = [f"{doc_dir}/{value}" if doc_dir else value, f"{folder}/{value}" if folder else value]
    known = set(paths)
    for candidate in candidates:
        normalised = _normalise(candidate)
        if normalised in known:
            return normalised
    suffix = "/" + value.lstrip("/")
    for path in paths:
        if path.endswith(suffix):
            return path
    return None


def _normalise(path: str) -> str:
    parts: list[str] = []
    for part in path.replace("\\", "/").split("/"):
        if part in {"", "."}:
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)
    return "/".join(parts)


# --- import ------------------------------------------------------------------


class _Fetcher:
    """Caches downloaded blobs and enforces the import budget."""

    def __init__(self, client: GitHubClient, owner: str, repo: str, by_path: dict[str, dict[str, Any]]):
        self._client = client
        self._owner = owner
        self._repo = repo
        self._by_path = by_path
        self._cache: dict[str, bytes] = {}
        self.downloads = 0

    @property
    def paths(self) -> list[str]:
        """Every path in the imported scope, so image lookups see the whole tree."""
        return list(self._by_path)

    def __call__(self, path: str) -> bytes:
        if path in self._cache:
            return self._cache[path]
        entry = self._by_path.get(path)
        if not entry:
            raise GitHubImportError(f"{path} is not in the repository tree")
        if self.downloads >= MAX_DOWNLOAD_FILES:
            raise GitHubImportError(
                f"Too many files to download ({MAX_DOWNLOAD_FILES} limit) — narrow down the folder."
            )
        data = self._client.blob(self._owner, self._repo, str(entry["sha"]))
        if len(data) > MAX_FILE_BYTES:
            raise GitHubImportError(f"{path} exceeds the {MAX_FILE_BYTES // (1024 * 1024)} MB import limit")
        self.downloads += 1
        self._cache[path] = data
        return data


CONTENT_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
}


def _normalise_yaml_slugs(yaml_text: str) -> str:
    """Make a repo's `lab.category` / `lab.module` schema slugs.

    Authors write human labels ("Agent Security") and the schema only accepts
    `^[a-z0-9][a-z0-9-]{0,63}$`, which failed the whole import. A slug already valid is
    left untouched; a field the repo does not declare is not invented here.
    """
    try:
        document = yaml.safe_load(yaml_text)
    except yaml.YAMLError:
        return yaml_text
    if not isinstance(document, dict):
        return yaml_text
    lab = document.get("lab")
    if not isinstance(lab, dict):
        return yaml_text
    changed = False
    for field_name in ("category", "module"):
        value = lab.get(field_name)
        if isinstance(value, str) and value.strip():
            slug = slugify(value, 64)
            if slug != value:
                lab[field_name] = slug
                changed = True
    return yaml.safe_dump(document, sort_keys=False, allow_unicode=True) if changed else yaml_text


def import_from_github(
    db: Any,
    *,
    url: str,
    ref: str | None = None,
    folder: str | None = None,
    category: str = "linux",
    module: str | None = None,
    profile: str = "linux-basic",
    level: str | None = None,
    duration_min: int | None = None,
    title: str | None = None,
    order: int | None = None,
    dry_run: bool = False,
    limit: int | None = None,
    user_id: str | None = None,
    client: Any | None = None,
    token: str | None = None,
) -> dict[str, Any]:
    """Import every lab found in a GitHub repo (or folder) as draft documents."""
    parsed = parse_repo_url(url, ref, folder)
    folder_clean = _clean_folder(parsed.folder or folder)
    owns_client = client is None
    effective_token = token or None
    if client is None:
        # Without a token the REST API allows only 60 requests an hour and an import
        # needs several, so the source archive is used instead: it is not rate
        # limited and costs one request. With a token the API is used (and handles
        # private repos).
        if effective_token:
            client = GitHubClient(effective_token)
        else:
            client = TarballClient(parsed.owner, parsed.repo, parsed.ref or "main", token=None)
    try:
        if getattr(client, "is_archive", False) and not parsed.ref:
            # The archive URL needs a real branch/tag name, so ask the API for the
            # default branch when the link did not name one.
            default = _default_branch(parsed.owner, parsed.repo, effective_token)
            if default:
                client.close()
                client = TarballClient(parsed.owner, parsed.repo, default, token=None)
        resolved_ref = client.resolve_ref(parsed.owner, parsed.repo, parsed.ref)
        entries = client.tree(parsed.owner, parsed.repo, resolved_ref)
        candidates, skipped = discover_labs(entries, folder_clean)
        if not candidates:
            raise GitHubImportError(
                "No lab documents found. The importer looks for a lab.yaml, a README.md, "
                "or any .md file whose headings become steps."
            )
        if limit is not None and limit > 0:
            candidates = candidates[:limit]
        by_path = {str(e["path"]): e for e in entries}
        fetch = _Fetcher(client, parsed.owner, parsed.repo, by_path)

        imported: list[dict[str, Any]] = []
        for candidate in candidates:
            try:
                item = _import_one(
                    db,
                    candidate,
                    fetch=fetch,
                    category=category,
                    module=module,
                    profile=profile,
                    level=level,
                    duration_min=duration_min,
                    title=title,
                    order=order,
                    dry_run=dry_run,
                    user_id=user_id,
                )
            except GitHubImportError as exc:
                item = {
                    "id": candidate.slug,
                    "title": candidate.slug,
                    "ok": False,
                    "problems": [str(exc)],
                    "warnings": [],
                    "images": [],
                    "source": candidate.doc_path,
                }
            imported.append(item)
        return {
            "repo": f"{parsed.owner}/{parsed.repo}",
            "ref": resolved_ref,
            "folder": folder_clean,
            "dryRun": dry_run,
            "imported": imported,
            "skipped": skipped,
            "count": len(imported),
            "filesDownloaded": fetch.downloads,
        }
    finally:
        if owns_client:
            client.close()


def _import_one(
    db: Any,
    candidate: LabCandidate,
    *,
    fetch: Callable[[str], bytes],
    category: str,
    module: str | None,
    profile: str,
    level: str | None,
    duration_min: int | None,
    title: str | None,
    order: int | None,
    dry_run: bool,
    user_id: str | None,
) -> dict[str, Any]:
    """Convert one candidate document into a draft lab document."""
    warnings: list[str] = []
    image_paths: list[str] = []
    stored_images: list[str] = []
    text = fetch(candidate.doc_path).decode("utf-8-sig", errors="replace")

    if candidate.kind == "yaml":
        lab_id = _yaml_lab_id(text) or candidate.slug
        yaml_text = text
        targets = _yaml_image_targets(text)
        kind = "yaml"
        yaml_text = _normalise_yaml_slugs(yaml_text)
    else:
        lab_id = slugify(candidate.slug)
        spec_dict = import_readme(text, lab_id=lab_id, category=category, module=module or None, profile=profile)
        if title and title.strip():
            spec_dict["lab"]["title"] = title.strip()
        if level in {"beginner", "intermediate", "advanced"}:
            spec_dict["lab"]["level"] = level
        if duration_min is not None:
            spec_dict["lab"]["durationMin"] = max(1, min(int(duration_min), 480))
        targets = _md_image_targets(text)
        yaml_text = yaml.safe_dump(spec_dict, sort_keys=False, allow_unicode=True)
        kind = "markdown"

    replacements: dict[str, str] = {}
    for target in targets:
        if _local_target(target) is None:
            continue
        hit = _resolve_image(fetch.paths, candidate.doc_path, target, None)
        if hit is None:
            warnings.append(f"image {target!r} is not in the repository folder")
            continue
        if hit in replacements:
            continue
        if dry_run:
            replacements[target] = f"/api/assets/{lab_id}/{_name(hit)}"
            image_paths.append(hit)
            continue
        try:
            data = fetch(hit)
            row = documents.save_asset(
                db, lab_id, _name(hit), CONTENT_TYPES.get(hit.lower()[-5:], "application/octet-stream"), data
            )
            stored_images.append(row.filename)
            replacements[target] = f"/api/assets/{lab_id}/{row.filename}"
            image_paths.append(hit)
        except (GitHubImportError, documents.DocumentError) as exc:
            warnings.append(f"image {hit!r} not imported: {exc}")

    if kind == "yaml":
        yaml_text = _rewrite_yaml_images(yaml_text, replacements)
    else:
        document = yaml.safe_load(yaml_text)
        for step in document.get("steps", []):
            for block_spec in step.get("blocks", []):
                image = block_spec.get("image")
                if isinstance(image, str) and image in replacements:
                    block_spec["image"] = replacements[image]
        yaml_text = yaml.safe_dump(document, sort_keys=False, allow_unicode=True)

    problems: list[str] = []
    parsed_spec = None
    try:
        parsed_spec = documents.parse_spec(yaml_text)
        problems.extend(documents.validate_document(parsed_spec))
        problems.extend(_unknown_check_ids(parsed_spec))
    except documents.DocumentError as exc:
        problems.append(str(exc))

    result: dict[str, Any] = {
        "id": lab_id,
        "title": parsed_spec.lab.title if parsed_spec is not None else candidate.slug,
        "source": candidate.doc_path,
        "kind": kind,
        "ok": not problems,
        "problems": problems,
        "warnings": warnings,
        "images": stored_images or [_name(p) for p in image_paths],
    }
    if dry_run:
        result["status"] = "draft"
        return result
    try:
        doc = documents.save_document(db, lab_id, yaml_text, user_id, order=order)
    except documents.DocumentError as exc:
        result["ok"] = False
        result["problems"] = [*problems, str(exc)]
        result["status"] = "draft"
        return result
    result["status"] = doc.status
    result["title"] = doc.title
    return result


def _yaml_lab_id(yaml_text: str) -> str | None:
    try:
        data = yaml.safe_load(yaml_text)
    except yaml.YAMLError:
        return None
    if isinstance(data, dict) and isinstance(data.get("lab"), dict):
        value = data["lab"].get("id")
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _rewrite_yaml_images(yaml_text: str, replacements: dict[str, str]) -> str:
    for old, new in replacements.items():
        yaml_text = yaml_text.replace(old, new)
    return yaml_text


def _unknown_check_ids(spec: Any) -> list[str]:
    problems: list[str] = []
    for step in getattr(spec, "steps", []):
        for check_id in step.checks:
            if not registry.known(check_id):
                problems.append(f"step {step.id}: unknown check id {check_id!r}")
    return problems
