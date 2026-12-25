import { Fragment, useEffect, useMemo, useState, type ChangeEvent } from 'react';
import { api, ApiError } from '../api/client';
import type {
  AdminAsset,
  AdminImportResult,
  AdminLabDetail,
  AdminLabDoc,
  AdminLabMeta,
  AdminModule,
  AdminSaveResult,
  GitHubImportResult,
} from '../api/types';
import { Icon } from '../components/Icon';
import './admin.css';

type Tab = 'labs' | 'modules' | 'users';

interface Toast {
  kind: 'ok' | 'error';
  text: string;
}

/** Admin panel (§4.4): authored lab content lives in the database, not on disk.
 *  Upload a Markdown lab (+ its images/diagrams), edit the generated spec, publish a
 *  version, and manage the module registry and user accounts. Author/admin only. */
export function AdminPage() {
  const [tab, setTab] = useState<Tab>('labs');
  const [docs, setDocs] = useState<AdminLabDoc[]>([]);
  const [moduleRows, setModuleRows] = useState<AdminModule[]>([]);
  const [users, setUsers] = useState<Array<{ id: string; email: string; role: string }>>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [yaml, setYaml] = useState('');
  const [problems, setProblems] = useState<string[]>([]);
  const [toast, setToast] = useState<Toast | null>(null);
  const [busy, setBusy] = useState(false);
  const [version, setVersion] = useState('1.0.0');
  const [editOrder, setEditOrder] = useState('');
  const [labAssets, setLabAssets] = useState<AdminAsset[]>([]);
  const [query, setQuery] = useState('');
  const [resetPw, setResetPw] = useState<Record<string, string>>({});
  const [userMessage, setUserMessage] = useState<string | null>(null);
  const [profiles, setProfiles] = useState<Array<{ id: string; label: string }>>([
    { id: 'linux-basic', label: 'ubuntu 22.04 · linux-basic' },
    { id: 'docker-basic', label: 'docker-in-docker · docker-basic' },
  ]);

  // --- Markdown import (document + images/diagrams folder) ---
  const [mdFile, setMdFile] = useState<{ file: File; relName: string } | null>(null);
  const [mdAssets, setMdAssets] = useState<Array<{ file: File; relName: string }>>([]);
  const [impLabId, setImpLabId] = useState('');
  const [impCategory, setImpCategory] = useState('linux');
  const [impCategoryNew, setImpCategoryNew] = useState('');
  const [impModule, setImpModule] = useState('__new__');
  const [impModuleNew, setImpModuleNew] = useState('');
  const [impProfile, setImpProfile] = useState('linux-basic');
  const [impLevel, setImpLevel] = useState('');
  const [impDuration, setImpDuration] = useState('');
  const [impOrder, setImpOrder] = useState('');
  const [impTitle, setImpTitle] = useState('');
  const [impBusy, setImpBusy] = useState(false);
  const [impWarnings, setImpWarnings] = useState<string[]>([]);

  const [newModuleTitle, setNewModuleTitle] = useState('');
  const [newModuleCategory, setNewModuleCategory] = useState('linux');
  const [newModuleOrder, setNewModuleOrder] = useState('');
  const [ghUrl, setGhUrl] = useState('');
  const [ghRef, setGhRef] = useState('');
  const [ghFolder, setGhFolder] = useState('');
  const [ghCategory, setGhCategory] = useState('linux');
  const [ghCategoryNew, setGhCategoryNew] = useState('');
  const [ghModule, setGhModule] = useState('__new__');
  const [ghModuleNew, setGhModuleNew] = useState('');
  const [ghProfile, setGhProfile] = useState('linux-basic');
  const [ghLevel, setGhLevel] = useState('');
  const [ghDuration, setGhDuration] = useState('');
  const [ghOrder, setGhOrder] = useState('');
  const [ghTitle, setGhTitle] = useState('');
  const [ghBusy, setGhBusy] = useState(false);
  const [ghResult, setGhResult] = useState<GitHubImportResult | null>(null);
  const [expandedModule, setExpandedModule] = useState<string | null>(null);
  const [editingModule, setEditingModule] = useState<string | null>(null);
  const [moduleTitleDraft, setModuleTitleDraft] = useState('');
  const [moduleCategoryDraft, setModuleCategoryDraft] = useState('');
  const [meta, setMeta] = useState<AdminLabMeta>({});
  const [metaBusy, setMetaBusy] = useState(false);

  const ok = (text: string) => setToast({ kind: 'ok', text });
  const fail = (text: string) => setToast({ kind: 'error', text });

  const categories = useMemo(() => {
    const found = [...new Set(docs.map((d) => d.category).filter(Boolean))];
    return found.length ? found.sort() : ['linux', 'docker', 'aws', 'kubernetes'];
  }, [docs]);

  const modules = useMemo(() => {
    const fromDocs = docs.map((d) => d.module).filter(Boolean);
    const fromRegistry = moduleRows.map((m) => m.id);
    return [...new Set([...fromRegistry, ...fromDocs])].sort();
  }, [docs, moduleRows]);

  const visibleDocs = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return docs;
    return docs.filter((d) =>
      [d.id, d.title, d.category, d.module, d.status].some((v) => (v ?? '').toLowerCase().includes(needle)),
    );
  }, [docs, query]);

  const stats = useMemo(
    () => ({
      labs: docs.length,
      published: docs.filter((d) => d.status === 'published').length,
      drafts: docs.filter((d) => d.status !== 'published').length,
      modules: moduleRows.length,
      emptyModules: moduleRows.filter((m) => m.labs === 0).length,
    }),
    [docs, moduleRows],
  );

  async function refresh() {
    try {
      const res = await api.get<{ labs: AdminLabDoc[] }>('/admin/labs');
      setDocs(res.labs);
    } catch (e) {
      fail(e instanceof ApiError && e.status === 403 ? 'Author or admin role required.' : (e as Error).message);
    }
    try {
      const res = await api.get<{ modules: AdminModule[] }>('/admin/modules');
      setModuleRows(res.modules);
    } catch {
      setModuleRows([]);
    }
    try {
      const res = await api.get<{ users: Array<{ id: string; email: string; role: string }> }>('/auth/admin/users');
      setUsers(res.users);
    } catch {
      setUsers([]);
    }
    try {
      const res = await api.get<{ profiles: Array<{ id: string; label: string }> }>('/admin/profiles');
      if (res.profiles.length) setProfiles(res.profiles);
    } catch {
      /* keep the built-in fallback list */
    }
  }

  async function refreshAssets(id: string | null) {
    if (!id) {
      setLabAssets([]);
      return;
    }
    try {
      const res = await api.get<{ assets: AdminAsset[] }>(`/admin/labs/${id}/assets`);
      setLabAssets(res.assets);
    } catch {
      setLabAssets([]);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function open(id: string) {
    setSelected(id);
    setProblems([]);
    try {
      const detail = await api.get<AdminLabDetail>(`/admin/labs/${id}`);
      setYaml(detail.yaml);
      setEditOrder(detail.order === undefined ? '' : String(detail.order));
      const listed = docs.find((d) => d.id === id);
      setMeta({
        title: listed?.title ?? detail.title,
        category: listed?.category ?? '',
        module: listed?.module ?? '',
        level: '',
        durationMin: null,
        order: detail.order ?? 0,
      });
      void refreshAssets(id);
    } catch (e) {
      fail((e as Error).message);
    }
  }

  async function saveMeta() {
    const id = selected;
    if (!id) return;
    setMetaBusy(true);
    try {
      await api.put(`/admin/labs/${id}/meta`, {
        title: meta.title?.trim() || null,
        category: meta.category?.trim() || null,
        module: meta.module?.trim() || null,
        level: meta.level || null,
        durationMin: meta.durationMin === undefined || meta.durationMin === null ? null : Number(meta.durationMin),
        order: meta.order === undefined || meta.order === null ? null : Number(meta.order),
      });
      ok(`Updated catalogue details for ${id}`);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'could not update this lab');
    } finally {
      setMetaBusy(false);
    }
  }

  function startModuleEdit(m: AdminModule) {
    setEditingModule(m.id);
    setModuleTitleDraft(m.title);
    setModuleCategoryDraft(m.category || '');
  }

  async function saveModuleEdit(id: string) {
    const title = moduleTitleDraft.trim();
    if (!title) {
      fail('Module name cannot be empty.');
      return;
    }
    try {
      await api.put(`/admin/modules/${id}`, { title, category: moduleCategoryDraft.trim() || '' });
      ok(`Module ${id} updated`);
      setEditingModule(null);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'could not update that module');
    }
  }

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    file.text().then((text) => {
      setYaml(text);
      ok(`Loaded ${file.name}`);
    });
  }

  function relName(file: File): string {
    return (file as File & { webkitRelativePath?: string }).webkitRelativePath || file.name;
  }

  function onMdFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setMdFile({ file, relName: file.name });
    const stem = file.name.replace(/\.[^.]+$/, '');
    if (!impLabId && stem.toLowerCase() !== 'readme') setImpLabId(stem);
    ok(`Selected document ${file.name}`);
  }

  function onFolder(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    if (!files.length) return;
    const mds = files.filter((f) => /\.(md|markdown)$/i.test(f.name));
    const md =
      mds.find((f) => /readme/i.test(f.name)) ??
      mds.sort((a, b) => relName(a).length - relName(b).length)[0];
    if (!md) {
      fail('That folder has no .md file — pick the lab document first.');
      return;
    }
    setMdFile({ file: md, relName: relName(md) });
    setMdAssets(files.filter((f) => f !== md).map((f) => ({ file: f, relName: relName(f) })));
    const stem = md.name.replace(/\.[^.]+$/, '');
    if (!impLabId && stem.toLowerCase() !== 'readme') setImpLabId(stem);
    ok(`Folder loaded: ${md.name} + ${files.length - 1} image/diagram file(s)`);
  }

  function onMdAssets(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    setMdAssets((prev) => {
      const merged = [...prev];
      for (const f of files) {
        if (!merged.some((a) => a.relName === relName(f))) merged.push({ file: f, relName: relName(f) });
      }
      return merged;
    });
  }

  async function submitImport() {
    if (!mdFile) {
      fail('Choose a .md document (or a folder containing one) first.');
      return;
    }
    const category = (impCategory === '__new__' ? impCategoryNew.trim() : impCategory).trim();
    const moduleName = (impModule === '__new__' ? impModuleNew.trim() : impModule).trim();
    if (!category) {
      fail('Category is required — pick one or type a new category.');
      return;
    }
    if (impModule === '__new__' && !moduleName) {
      fail('New module name is required — type it, or pick an existing module.');
      return;
    }
    const wantedId = impLabId.trim().toLowerCase();
    if (wantedId && docs.some((d) => d.id === wantedId)) {
      if (!window.confirm(`A lab "${wantedId}" already exists. Re-importing replaces its draft — continue?`)) return;
    }
    setImpBusy(true);
    setProblems([]);
    setImpWarnings([]);
    try {
      const fd = new FormData();
      fd.append('file', mdFile.file, mdFile.relName);
      for (const asset of mdAssets) fd.append('images', asset.file, asset.relName);
      if (impLabId.trim()) fd.append('labId', impLabId.trim());
      fd.append('category', category);
      if (moduleName) fd.append('module', moduleName);
      fd.append('profile', impProfile);
      if (impLevel) fd.append('level', impLevel);
      if (impDuration) fd.append('durationMin', impDuration);
      if (impOrder !== '') fd.append('order', impOrder);
      if (impTitle.trim()) fd.append('title', impTitle.trim());
      const res = await api.postForm<AdminImportResult>('/admin/labs/import-markdown', fd);
      setImpWarnings(res.warnings);
      setProblems(res.problems);
      ok(`Imported "${res.title}" (${res.id}) as a draft — ${res.steps} step(s), ${res.assets.length} image(s).`);
      setMdFile(null);
      setMdAssets([]);
      await refresh();
      await open(res.id);
    } catch (e) {
      fail(e instanceof Error ? e.message : 'Markdown import failed');
    } finally {
      setImpBusy(false);
    }
  }

  async function attachAssets(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    if (!selected || !files.length) return;
    const fd = new FormData();
    for (const f of files) fd.append('files', f, relName(f));
    try {
      const res = await api.postForm<{ assets: string[]; warnings: string[] }>(`/admin/labs/${selected}/assets`, fd);
      ok(`Attached ${res.assets.length} image(s) to ${selected}`);
      if (res.warnings.length) fail(res.warnings.join('; '));
      await refreshAssets(selected);
    } catch (e) {
      fail(e instanceof Error ? e.message : 'image upload failed');
    }
    event.target.value = '';
  }

  async function removeAsset(filename: string) {
    if (!selected) return;
    try {
      await api.delete(`/admin/labs/${selected}/assets/${encodeURIComponent(filename)}`);
      await refreshAssets(selected);
      ok(`Removed ${filename}`);
    } catch (e) {
      fail(e instanceof Error ? e.message : 'could not delete that image');
    }
  }

  function idFromYaml(text: string): string | null {
    const match = /^\s{2}id:\s*([a-z0-9][a-z0-9-]*)\s*$/m.exec(text);
    return match ? match[1] : null;
  }

  async function save() {
    setBusy(true);
    setProblems([]);
    try {
      const id = selected ?? idFromYaml(yaml);
      if (!id) {
        fail('Could not find lab.id in the YAML — add "id:" under "lab:".');
        return;
      }
      const order = editOrder.trim() === '' ? null : Number(editOrder);
      const res = await api.put<AdminSaveResult>(`/admin/labs/${id}`, { yaml, order });
      setSelected(res.id);
      setProblems(res.problems);
      ok(`Saved ${res.id} (status: ${res.status})`);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'save failed');
    } finally {
      setBusy(false);
    }
  }

  async function publish() {
    const id = selected ?? idFromYaml(yaml);
    if (!id) return;
    setBusy(true);
    try {
      const res = await api.post<{ labId: string; version: string; sha256: string }>(
        `/admin/labs/${id}/publish`,
        { version },
      );
      ok(`Published ${res.labId} v${res.version} (${res.sha256.slice(0, 12)}…)`);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'publish failed');
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string) {
    if (!window.confirm(`Delete the stored document ${id}?`)) return;
    setBusy(true);
    try {
      await api.delete(`/admin/labs/${id}`);
      if (selected === id) {
        setSelected(null);
        setYaml('');
        setLabAssets([]);
        setEditOrder('');
      }
      ok(`Deleted ${id}`);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'delete failed');
    } finally {
      setBusy(false);
    }
  }

  async function createModule() {
    const title = newModuleTitle.trim();
    if (!title) {
      fail('Module name is required.');
      return;
    }
    setBusy(true);
    try {
      const order = newModuleOrder.trim() === '' ? null : Number(newModuleOrder);
      const row = await api.post<AdminModule>('/admin/modules', {
        name: title,
        title,
        category: newModuleCategory.trim() || 'linux',
        order,
      });
      ok(`Module "${row.title}" is ready — upload a .md lab into it, or it already has a card on the grid.`);
      setNewModuleTitle('');
      setNewModuleOrder('');
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'could not create that module');
    } finally {
      setBusy(false);
    }
  }

  async function saveModuleOrder(id: string, order: number) {
    if (!Number.isFinite(order) || order < 0) return;
    try {
      await api.put(`/admin/modules/${id}/order`, { order });
      ok(`Module ${id} moved to position ${order}`);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'could not move that module');
    }
  }

  async function removeModule(id: string, labs: number, cascade = false) {
    const warn = cascade
      ? `Delete module "${id}" completely?` +
        (labs > 0 ? ` Its ${labs} lab(s) are deleted too and it disappears from the grid for good.` : '')
      : labs > 0
        ? `Remove module "${id}" from the registry? ${labs} lab(s) still use it and stay in the catalogue.`
        : `Remove module "${id}"?`;
    if (!window.confirm(warn)) return;
    try {
      await api.delete(`/admin/modules/${id}${cascade ? '?cascade=true' : ''}`);
      ok(cascade ? `Module ${id} and its labs deleted` : `Module ${id} removed`);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'could not remove that module');
    }
  }

  async function moveLab(id: string, order: number) {
    if (!Number.isFinite(order) || order < 0) return;
    try {
      await api.put(`/admin/labs/${id}/order`, { order });
      ok(`${id} moved to position ${order}`);
      await refresh();
    } catch (e) {
      fail(e instanceof Error ? e.message : 'could not move that lab');
    }
  }

  async function runGitHubImport(dryRun: boolean) {
    if (!ghUrl.trim()) {
      fail('Paste the GitHub repository URL (or owner/repo) first.');
      return;
    }
    const category = (ghCategory === '__new__' ? ghCategoryNew.trim() : ghCategory).trim();
    const moduleName = (ghModule === '__new__' ? ghModuleNew.trim() : ghModule).trim();
    if (!category) {
      fail('Category is required — pick one or type a new category.');
      return;
    }
    if (ghModule === '__new__' && !moduleName) {
      fail('New module name is required — type it, or pick an existing module.');
      return;
    }
    setGhBusy(true);
    setGhResult(null);
    try {
      const result = await api.post<GitHubImportResult>('/admin/github/import', {
        url: ghUrl.trim(),
        ref: ghRef.trim() || null,
        folder: ghFolder.trim() || null,
        category,
        module: moduleName || null,
        profile: ghProfile,
        title: ghTitle.trim() || null,
        level: ghLevel || null,
        durationMin: ghDuration.trim() === '' ? null : Number(ghDuration),
        order: ghOrder.trim() === '' ? null : Number(ghOrder),
        dryRun,
      });
      setGhResult(result);
      if (dryRun) {
        ok(`Found ${result.count} lab(s) in ${result.repo}@${result.ref} — nothing saved yet.`);
      } else {
        const good = result.imported.filter((i) => i.ok).length;
        ok(`Imported ${good} of ${result.count} lab(s) from ${result.repo}@${result.ref} as drafts.`);
        await refresh();
      }
    } catch (e) {
      fail(e instanceof Error ? e.message : 'GitHub import failed');
    } finally {
      setGhBusy(false);
    }
  }

  async function resetPassword(email: string) {
    const password = (resetPw[email] ?? '').trim();
    if (password.length < 4) {
      setUserMessage(`Password for ${email} needs at least 4 characters.`);
      return;
    }
    try {
      await api.post('/auth/admin/users/reset-password', { email, password });
      setUserMessage(`Password reset for ${email} — they can sign in with the new password now.`);
      setResetPw((p) => ({ ...p, [email]: '' }));
    } catch (e) {
      setUserMessage(e instanceof Error ? e.message : 'password reset failed');
    }
  }

  return (
    <div className="admin-page">
      <header className="admin-hero">
        <div className="admin-hero-text">
          <span className="admin-eyebrow">Control room</span>
          <h1>Lab content &amp; modules</h1>
          <p>
            Upload a Markdown lab with its images, review the generated spec, publish a version, and keep the
            catalogue of modules in order. Everything is stored in the database.
          </p>
        </div>
        <div className="admin-stats" aria-label="Catalogue summary">
          <span className="admin-stat">
            <strong>{stats.labs}</strong>
            <span className="micro">labs</span>
          </span>
          <span className="admin-stat">
            <strong>{stats.published}</strong>
            <span className="micro">published</span>
          </span>
          <span className="admin-stat">
            <strong>{stats.drafts}</strong>
            <span className="micro">drafts</span>
          </span>
          <span className="admin-stat">
            <strong>{stats.modules}</strong>
            <span className="micro">modules</span>
          </span>
        </div>
      </header>

      <nav className="admin-tabs" role="tablist" aria-label="Admin sections">
        {(
          [
            { id: 'labs' as Tab, label: 'Labs & upload', icon: 'file' },
            { id: 'modules' as Tab, label: 'Modules', icon: 'grid' },
            { id: 'users' as Tab, label: 'Users', icon: 'lock' },
          ] as const
        ).map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            className={`admin-tab${tab === item.id ? ' active' : ''}`}
            onClick={() => setTab(item.id)}
          >
            <Icon name={item.icon} size={15} />
            {item.label}
            {item.id === 'labs' && <span className="admin-tab-count">{docs.length}</span>}
            {item.id === 'modules' && <span className="admin-tab-count">{stats.modules}</span>}
            {item.id === 'users' && <span className="admin-tab-count">{users.length}</span>}
          </button>
        ))}
      </nav>

      {toast && (
        <p className={`admin-toast ${toast.kind}`} role={toast.kind === 'error' ? 'alert' : 'status'}>
          <Icon name={toast.kind === 'error' ? 'alert' : 'check'} size={14} />
          <span>{toast.text}</span>
          <button type="button" aria-label="Dismiss message" onClick={() => setToast(null)}>
            ×
          </button>
        </p>
      )}

      {tab === 'labs' && (
        <div className="admin-panel" role="tabpanel" aria-label="Labs and upload">
          <section className="admin-card admin-github">
            <div className="admin-card-head">
              <h2>Import from GitHub</h2>
              <p className="admin-card-sub">
                Paste a repository URL (or <code>owner/repo</code>) — the importer finds every{' '}
                <code>lab.yaml</code> and <code>README.md</code>/<code>.md</code> lab, downloads the images
                they reference, and stores each one as a draft you can review and publish.
              </p>
            </div>
            <div className="admin-fields-grid">
              <label className="admin-field admin-field-wide">
                <span>Repository URL <em>or owner/repo</em></span>
                <input
                  value={ghUrl}
                  onChange={(e) => setGhUrl(e.target.value)}
                  placeholder="https://github.com/owner/repo or owner/repo"
                />
              </label>
              <label className="admin-field">
                <span>Branch / tag <em>default branch</em></span>
                <input value={ghRef} onChange={(e) => setGhRef(e.target.value)} placeholder="main" />
              </label>
              <label className="admin-field">
                <span>Folder <em>optional subtree</em></span>
                <input value={ghFolder} onChange={(e) => setGhFolder(e.target.value)} placeholder="labs/docker" />
              </label>
              <label className="admin-field">
                <span>Category</span>
                <select value={ghCategory} onChange={(e) => setGhCategory(e.target.value)}>
                  {categories.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                  <option value="__new__">+ New category…</option>
                </select>
              </label>
              {ghCategory === '__new__' && (
                <label className="admin-field">
                  <span>New category name</span>
                  <input
                    value={ghCategoryNew}
                    onChange={(e) => setGhCategoryNew(e.target.value)}
                    placeholder="e.g. Networking"
                  />
                </label>
              )}
              <label className="admin-field">
                <span>Module</span>
                <select value={ghModule} onChange={(e) => setGhModule(e.target.value)}>
                  {modules.map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                  <option value="__new__">+ New module…</option>
                </select>
              </label>
              {ghModule === '__new__' && (
                <label className="admin-field">
                  <span>New module name</span>
                  <input
                    value={ghModuleNew}
                    onChange={(e) => setGhModuleNew(e.target.value)}
                    placeholder="e.g. Linux Networking Basics"
                  />
                </label>
              )}
              <label className="admin-field">
                <span>Environment profile</span>
                <select value={ghProfile} onChange={(e) => setGhProfile(e.target.value)}>
                  {profiles.map((p) => (
                    <option key={p.id} value={p.id}>{p.label}</option>
                  ))}
                </select>
              </label>
              <label className="admin-field">
                <span>Level</span>
                <select value={ghLevel} onChange={(e) => setGhLevel(e.target.value)}>
                  <option value="">From document</option>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </label>
              <label className="admin-field">
                <span>Duration <em>minutes</em></span>
                <input
                  type="number"
                  min={5}
                  max={480}
                  value={ghDuration}
                  onChange={(e) => setGhDuration(e.target.value)}
                  placeholder="From document"
                />
              </label>
              <label className="admin-field">
                <span>Order <em>position in the catalogue</em></span>
                <input
                  type="number"
                  min={0}
                  value={ghOrder}
                  onChange={(e) => setGhOrder(e.target.value)}
                  placeholder="e.g. 30"
                />
              </label>
              <label className="admin-field">
                <span>Lab title <em>shown on the card</em></span>
                <input
                  value={ghTitle}
                  onChange={(e) => setGhTitle(e.target.value)}
                  placeholder="From the document heading"
                />
              </label>
            </div>
            <div className="admin-actions-row">
              <button type="button" className="btn" disabled={ghBusy || !ghUrl.trim()} onClick={() => void runGitHubImport(true)}>
                {ghBusy ? 'Checking…' : 'Check repository'}
              </button>
              <button
                type="button"
                className="btn btn-primary"
                disabled={ghBusy || !ghUrl.trim()}
                onClick={() => void runGitHubImport(false)}
              >
                Import labs
              </button>
              <span className="micro">Nothing is saved until you press Import labs.</span>
            </div>
            {ghResult && (
              <div className="admin-gh-result">
                <p className="admin-gh-summary">
                  <Icon name={ghResult.dryRun ? 'search' : 'check'} size={14} />
                  <strong>{ghResult.repo}</strong> @ <code>{ghResult.ref}</code>
                  {ghResult.folder ? ` / ${ghResult.folder}` : ''} · {ghResult.count} lab(s)
                  {ghResult.filesDownloaded ? ` · ${ghResult.filesDownloaded} file(s) read` : ''}
                  {ghResult.dryRun ? ' · dry run' : ''}
                </p>
                {ghResult.imported.map((item) => (
                  <div key={item.id} className="admin-gh-item">
                    <span className="admin-gh-name">
                      <strong>{item.title || item.id}</strong>
                      <code>{item.id}</code>
                      {item.status && <span className={`admin-status ${item.status === 'published' ? 'is-published' : 'is-draft'}`}>{item.status}</span>}
                    </span>
                    <span className="admin-gh-meta">
                      {item.kind === 'yaml' ? 'lab.yaml' : 'markdown'} · {item.source}
                      {item.images.length > 0 ? ` · ${item.images.length} image(s)` : ''}
                    </span>
                    {item.warnings.map((w) => (
                      <span key={w} className="admin-gh-warn">{w}</span>
                    ))}
                    {item.problems.map((p) => (
                      <span key={p} className="admin-gh-problem">{p}</span>
                    ))}
                  </div>
                ))}
                {ghResult.skipped.length > 0 && (
                  <p className="admin-gh-skipped">Skipped: {ghResult.skipped.join('; ')}</p>
                )}
              </div>
            )}
          </section>

          <section className="admin-card admin-upload">
            <div className="admin-card-head">
              <h2>Upload a Markdown lab</h2>
              <p className="admin-card-sub">
                Pick a <strong>.md</strong> document, or the whole folder with its{' '}
                <strong>images / diagrams</strong>. Every <code>##</code> heading becomes a step and images are
                stored with the lab, so the guide renders them dynamically.
              </p>
            </div>

            <div className="admin-dropzone">
              <label className="admin-file admin-file-lg">
                <Icon name="file" size={16} />
                .md document
                <input type="file" accept=".md,.markdown,text/markdown" onChange={onMdFile} />
              </label>
              <label className="admin-file admin-file-lg">
                <Icon name="grid" size={16} />
                Lab folder (.md + images)
                <input
                  type="file"
                  multiple
                  {...({ webkitdirectory: '' } as Record<string, string>)}
                  onChange={onFolder}
                />
              </label>
              <label className="admin-file admin-file-lg">
                <Icon name="panel" size={16} />
                Add images / diagrams
                <input type="file" multiple accept="image/*,.svg" onChange={onMdAssets} />
              </label>
            </div>

            {mdFile && (
              <p className="admin-chosen">
                <Icon name="check" size={14} />
                <strong>{mdFile.relName}</strong>
                {mdAssets.length > 0 && <span>· {mdAssets.length} image file(s): {mdAssets.map((a) => a.relName).join(', ')}</span>}
              </p>
            )}

            <div className="admin-fields-grid">
              <label className="admin-field">
                <span>Lab ID <em>blank = from file or title</em></span>
                <input value={impLabId} onChange={(e) => setImpLabId(e.target.value)} placeholder="my-networking-lab" />
              </label>
              <label className="admin-field">
                <span>Lab title <em>shown on the card</em></span>
                <input value={impTitle} onChange={(e) => setImpTitle(e.target.value)} placeholder="From the # heading" />
              </label>
              <label className="admin-field">
                <span>Category</span>
                <select value={impCategory} onChange={(e) => setImpCategory(e.target.value)}>
                  {categories.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                  <option value="__new__">+ New category…</option>
                </select>
              </label>
              {impCategory === '__new__' && (
                <label className="admin-field">
                  <span>New category name</span>
                  <input value={impCategoryNew} onChange={(e) => setImpCategoryNew(e.target.value)} placeholder="e.g. Networking" />
                </label>
              )}
              <label className="admin-field">
                <span>Module</span>
                <select value={impModule} onChange={(e) => setImpModule(e.target.value)}>
                  {modules.map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                  <option value="__new__">+ New module…</option>
                </select>
              </label>
              {impModule === '__new__' && (
                <label className="admin-field">
                  <span>New module name</span>
                  <input value={impModuleNew} onChange={(e) => setImpModuleNew(e.target.value)} placeholder="e.g. Linux Networking Basics" />
                </label>
              )}
              <label className="admin-field">
                <span>Environment profile</span>
                <select value={impProfile} onChange={(e) => setImpProfile(e.target.value)}>
                  {profiles.map((p) => (
                    <option key={p.id} value={p.id}>{p.label}</option>
                  ))}
                </select>
              </label>
              <label className="admin-field">
                <span>Level</span>
                <select value={impLevel} onChange={(e) => setImpLevel(e.target.value)}>
                  <option value="">From document</option>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </label>
              <label className="admin-field">
                <span>Duration <em>minutes</em></span>
                <input type="number" min={5} max={480} value={impDuration} onChange={(e) => setImpDuration(e.target.value)} placeholder="From document" />
              </label>
              <label className="admin-field">
                <span>Order <em>position in the catalogue</em></span>
                <input type="number" min={0} value={impOrder} onChange={(e) => setImpOrder(e.target.value)} placeholder="e.g. 30" />
              </label>
            </div>

            <div className="admin-actions-row">
              <button type="button" className="btn btn-primary" disabled={impBusy || !mdFile} onClick={() => void submitImport()}>
                {impBusy ? 'Importing…' : 'Import Markdown lab'}
              </button>
              <span className="micro">Creates a draft — review the spec, then publish from the editor.</span>
            </div>

            {impWarnings.length > 0 && (
              <ul className="admin-problems" aria-label="Import warnings">
                {impWarnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            )}
          </section>

          <div className="admin-grid">
            <aside className="admin-card admin-list">
              <div className="admin-list-head">
                <h3>Stored labs</h3>
                <span className="micro">{visibleDocs.length} of {docs.length}</span>
              </div>
              <label className="admin-search">
                <Icon name="search" size={14} />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search title, module, status"
                  aria-label="Search stored labs"
                />
              </label>
              <div className="admin-rows">
                {visibleDocs.map((doc) => (
                  <div key={doc.id} className={`admin-row${selected === doc.id ? ' active' : ''}`}>
                    <button
                      type="button"
                      className="admin-open"
                      title={`Edit ${doc.id}`}
                      onClick={() => void open(doc.id)}
                    >
                      <strong>{doc.title || doc.id}</strong>
                      <span>
                        {doc.category} / {doc.module}
                        {doc.latestVersion ? ` · v${doc.latestVersion}` : ''}
                      </span>
                      <span className={`admin-status ${doc.status === 'published' ? 'is-published' : 'is-draft'}`}>
                        {doc.status}
                      </span>
                    </button>
                    <button
                      type="button"
                      className="admin-edit-btn"
                      aria-label={`Edit ${doc.id}`}
                      title="Edit this lab"
                      onClick={() => void open(doc.id)}
                    >
                      <Icon name="file" size={14} />
                    </button>
                    <input
                      className="admin-row-order"
                      type="number"
                      min={0}
                      defaultValue={doc.order ?? 0}
                      aria-label={`Position of ${doc.id}`}
                      title="Position inside the module"
                      onBlur={(e) => {
                        const next = Number(e.target.value);
                        if (Number.isFinite(next) && next !== (doc.order ?? 0)) void moveLab(doc.id, next);
                      }}
                    />
                    <button
                      type="button"
                      className="admin-del"
                      aria-label={`Delete ${doc.id}`}
                      onClick={() => void remove(doc.id)}
                    >
                      <Icon name="x" size={14} />
                    </button>
                  </div>
                ))}
                {visibleDocs.length === 0 && <p className="admin-empty">No documents match.</p>}
              </div>
            </aside>

            <section className="admin-card admin-editor">
              <div className="admin-editor-head">
                <h3>{selected ? `Editing ${selected}` : 'Select a lab to edit'}</h3>
                <span className="micro">
                  {selected ? 'Edit the YAML, the catalogue details, or attach images — then save or publish.' : 'Pick a lab on the left, or upload one below.'}
                </span>
              </div>
              <div className="admin-toolbar">
                <label className="admin-file">
                  <Icon name="file" size={14} />
                  Upload lab.yaml
                  <input type="file" accept=".yaml,.yml,text/yaml" onChange={onFile} />
                </label>
                <label className="admin-inline-field">
                  Version
                  <input value={version} onChange={(e) => setVersion(e.target.value)} size={8} />
                </label>
                <label className="admin-inline-field">
                  Order
                  <input
                    type="number"
                    min={0}
                    value={editOrder}
                    onChange={(e) => setEditOrder(e.target.value)}
                    size={6}
                    aria-label="Catalogue order for this lab"
                    placeholder="0"
                  />
                </label>
                <label className="admin-file">
                  <Icon name="panel" size={14} />
                  Attach images
                  <input type="file" multiple accept="image/*,.svg" disabled={!selected} onChange={attachAssets} />
                </label>
                <span className="admin-toolbar-spacer" />
                <button type="button" className="btn" disabled={busy || !yaml.trim()} onClick={() => void save()}>
                  Save draft
                </button>
                <button type="button" className="btn btn-primary" disabled={busy || !yaml.trim()} onClick={() => void publish()}>
                  Publish
                </button>
              </div>

              {selected && (
                <div className="admin-assets" aria-label="Uploaded images for this lab">
                  <span className="micro">Images</span>
                  {labAssets.length === 0 && <span className="micro">none attached</span>}
                  {labAssets.map((a) => (
                    <span key={a.filename} className="admin-asset-chip">
                      <a href={a.url} target="_blank" rel="noreferrer">{a.filename}</a>
                      <button type="button" aria-label={`Delete ${a.filename}`} onClick={() => void removeAsset(a.filename)}>
                        <Icon name="x" size={12} />
                      </button>
                    </span>
                  ))}
                </div>
              )}

              <textarea
                className="admin-yaml"
                spellCheck={false}
                value={yaml}
                onChange={(e) => setYaml(e.target.value)}
                placeholder="Paste a lab.yaml here, or upload a file."
              />

              {selected && (
                <div className="admin-meta" aria-label="Catalogue details">
                  <span className="micro">Catalogue details</span>
                  <div className="admin-meta-grid">
                    <label className="admin-field">
                      <span>Title</span>
                      <input
                        value={meta.title ?? ''}
                        onChange={(e) => setMeta((m) => ({ ...m, title: e.target.value }))}
                        placeholder="Lab title"
                      />
                    </label>
                    <label className="admin-field">
                      <span>Category</span>
                      <input
                        value={meta.category ?? ''}
                        onChange={(e) => setMeta((m) => ({ ...m, category: e.target.value }))}
                        placeholder="linux"
                      />
                    </label>
                    <label className="admin-field">
                      <span>Module</span>
                      <select
                        value={meta.module ?? ''}
                        onChange={(e) => setMeta((m) => ({ ...m, module: e.target.value }))}
                      >
                        <option value="">— keep —</option>
                        {modules.map((m) => (
                          <option key={m} value={m}>{m}</option>
                        ))}
                      </select>
                    </label>
                    <label className="admin-field">
                      <span>Level</span>
                      <select
                        value={meta.level ?? ''}
                        onChange={(e) => setMeta((m) => ({ ...m, level: e.target.value }))}
                      >
                        <option value="">— keep —</option>
                        <option value="beginner">Beginner</option>
                        <option value="intermediate">Intermediate</option>
                        <option value="advanced">Advanced</option>
                      </select>
                    </label>
                    <label className="admin-field">
                      <span>Duration <em>min</em></span>
                      <input
                        type="number"
                        min={1}
                        max={480}
                        value={meta.durationMin ?? ''}
                        onChange={(e) =>
                          setMeta((m) => ({
                            ...m,
                            durationMin: e.target.value === '' ? null : Number(e.target.value),
                          }))
                        }
                        placeholder="60"
                      />
                    </label>
                    <label className="admin-field">
                      <span>Position</span>
                      <input
                        type="number"
                        min={0}
                        value={meta.order ?? ''}
                        onChange={(e) =>
                          setMeta((m) => ({
                            ...m,
                            order: e.target.value === '' ? null : Number(e.target.value),
                          }))
                        }
                        placeholder="0"
                      />
                    </label>
                  </div>
                  <div className="admin-actions-row">
                    <button
                      type="button"
                      className="btn"
                      disabled={metaBusy}
                      onClick={() => void saveMeta()}
                    >
                      {metaBusy ? 'Saving…' : 'Save details'}
                    </button>
                    <span className="micro">
                      Updates the grid card — the YAML document is left untouched.
                    </span>
                  </div>
                </div>
              )}

              {problems.length > 0 && (
                <ul className="admin-problems" aria-label="Validation problems">
                  {problems.map((p) => (
                    <li key={p}>{p}</li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </div>
      )}

      {tab === 'modules' && (
        <div className="admin-panel" role="tabpanel" aria-label="Modules">
          <section className="admin-card">
            <div className="admin-card-head">
              <h2>Modules ({moduleRows.length})</h2>
              <p className="admin-card-sub">
                A module is a card on the lab-groups page. Open a new one here, reorder cards by their position, and
                drop the ones you no longer need.
              </p>
            </div>
            <div className="admin-module-new">
              <label className="admin-field">
                <span>New module name</span>
                <input
                  value={newModuleTitle}
                  onChange={(e) => setNewModuleTitle(e.target.value)}
                  placeholder="e.g. Linux Networking Basics"
                />
              </label>
              <label className="admin-field">
                <span>Category</span>
                <input value={newModuleCategory} onChange={(e) => setNewModuleCategory(e.target.value)} placeholder="linux" />
              </label>
              <label className="admin-field">
                <span>Order</span>
                <input type="number" min={0} value={newModuleOrder} onChange={(e) => setNewModuleOrder(e.target.value)} placeholder="0" />
              </label>
              <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void createModule()}>
                Open module
              </button>
            </div>
            {moduleRows.length === 0 && <p className="admin-empty">No modules registered yet.</p>}
            <div className="admin-table">
              <div className="admin-table-head">
                <span>Module</span>
                <span>Category</span>
                <span>Labs</span>
                <span>Order</span>
                <span />
              </div>
              {moduleRows.map((m) => (
                <Fragment key={m.id}>
                <div className="admin-table-row">
                  {editingModule === m.id ? (
                    <>
                      <span className="admin-table-edit">
                        <input
                          className="admin-module-title-input"
                          value={moduleTitleDraft}
                          onChange={(e) => setModuleTitleDraft(e.target.value)}
                          aria-label={`Title for ${m.id}`}
                        />
                        <code>{m.id}</code>
                      </span>
                      <span>
                        <input
                          className="admin-module-cat-input"
                          value={moduleCategoryDraft}
                          onChange={(e) => setModuleCategoryDraft(e.target.value)}
                          aria-label={`Category for ${m.id}`}
                          placeholder="category"
                        />
                      </span>
                      <span>{m.labs}</span>
                      <span>
                        <input
                          className="admin-order-input"
                          type="number"
                          min={0}
                          defaultValue={m.order}
                          aria-label={`Order for ${m.title}`}
                          onBlur={(e) => {
                            const next = Number(e.target.value);
                            if (Number.isFinite(next) && next !== m.order) void saveModuleOrder(m.id, next);
                          }}
                        />
                      </span>
                      <span className="admin-table-actions">
                        <button type="button" className="btn btn-primary admin-btn-sm" onClick={() => void saveModuleEdit(m.id)}>
                          Save
                        </button>
                        <button type="button" className="btn admin-btn-sm" onClick={() => setEditingModule(null)}>
                          Cancel
                        </button>
                      </span>
                    </>
                  ) : (
                    <>
                      <span className="admin-table-name">
                        <strong>{m.title}</strong>
                        <code>{m.id}</code>
                      </span>
                      <span>{m.category || '—'}</span>
                      <span>{m.labs}</span>
                      <span>
                        <input
                          className="admin-order-input"
                          type="number"
                          min={0}
                          defaultValue={m.order}
                          aria-label={`Order for ${m.title}`}
                          onBlur={(e) => {
                            const next = Number(e.target.value);
                            if (Number.isFinite(next) && next !== m.order) void saveModuleOrder(m.id, next);
                          }}
                        />
                      </span>
                      <span className="admin-table-actions">
                        <button type="button" className="btn admin-btn-sm" onClick={() => startModuleEdit(m)}>
                          Edit
                        </button>
                        <button
                          type="button"
                          className="admin-ghost-danger admin-btn-sm"
                          onClick={() => void removeModule(m.id, m.labs, m.labs > 0)}
                          title="Delete this module (and every lab in it) — the module card disappears from the grid for good"
                        >
                          Delete
                        </button>
                      </span>
                    </>
                  )}
                </div>
                <div className="admin-module-labs-slot">
                  <button
                    type="button"
                    className="admin-module-toggle"
                    aria-expanded={expandedModule === m.id}
                    onClick={() => setExpandedModule(expandedModule === m.id ? null : m.id)}
                  >
                    <span className="admin-module-caret" aria-hidden>
                      {expandedModule === m.id ? '▾' : '▸'}
                    </span>
                    {expandedModule === m.id ? 'Hide labs' : `Show labs (${m.labs})`}
                  </button>
                </div>
                {expandedModule === m.id && (
                  <div className="admin-module-labs">
                    {docs.filter((d) => d.module === m.id).length === 0 && (
                      <p className="admin-empty">No labs in this module yet.</p>
                    )}
                    {docs
                      .filter((d) => d.module === m.id)
                      .sort((a, b) => (a.order ?? 0) - (b.order ?? 0) || a.title.localeCompare(b.title))
                      .map((d) => (
                        <div key={d.id} className="admin-module-lab">
                          <span className="admin-table-name">
                            <strong>{d.title}</strong>
                            <code>{d.id}</code>
                            <span className="chip">{d.status}</span>
                          </span>
                          <span className="admin-table-actions">
                            <button
                              type="button"
                              className="btn admin-btn-sm"
                              onClick={() => {
                                setTab('labs');
                                void open(d.id);
                              }}
                            >
                              Edit
                            </button>
                            <button
                              type="button"
                              className="admin-ghost-danger admin-btn-sm"
                              onClick={() => void remove(d.id)}
                            >
                              Delete
                            </button>
                          </span>
                        </div>
                      ))}
                  </div>
                )}
                </Fragment>
              ))}
            </div>
          </section>
        </div>
      )}

      {tab === 'users' && (
        <div className="admin-panel" role="tabpanel" aria-label="Users">
          <section className="admin-card">
            <div className="admin-card-head">
              <h2>Users ({users.length})</h2>
              <p className="admin-card-sub">
                Reset a forgotten student password here — the student signs in with the new password right away.
              </p>
            </div>
            {users.length === 0 && <p className="admin-empty">No users yet.</p>}
            {users.map((u) => (
              <div key={u.id} className="admin-user-row">
                <span className="admin-user-email">
                  {u.email} <span className="chip">{u.role}</span>
                </span>
                <span className="admin-user-reset">
                  <input
                    type="password"
                    aria-label={`New password for ${u.email}`}
                    placeholder="New password"
                    value={resetPw[u.email] ?? ''}
                    onChange={(e) => setResetPw((p) => ({ ...p, [u.email]: e.target.value }))}
                  />
                  <button type="button" className="btn" onClick={() => void resetPassword(u.email)}>
                    Reset password
                  </button>
                </span>
              </div>
            ))}
            {userMessage && (
              <p className="admin-message" role="status">
                {userMessage}
              </p>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
