"""Server-side lab environment profiles (§7.2) — never read from lab content.

A profile carries the image, display label, user, resource limits, network policy,
workspace volume and readiness probe. Core code knows only the profile id; changing the
profile (image, limits) must not require touching lab content or the frontend.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..config import settings


@dataclass(frozen=True)
class EnvironmentProfile:
    id: str
    display_label: str
    image: str
    user: str
    capabilities: tuple[str, ...]
    ready_probe_argv: tuple[str, ...]
    mem_limit_mb: int
    cpu_limit: float
    pids_limit: int
    network: str
    tmpfs: dict[str, str] = field(default_factory=dict)
    read_only_rootfs: bool = True
    workspace_dir: str = "/home/student"
    workdir: str = "/home/student"
    approved: bool = True


PROFILES: dict[str, EnvironmentProfile] = {
    "linux-basic": EnvironmentProfile(
        id="linux-basic",
        display_label="ubuntu 22.04 · linux-basic",
        image=settings.lab_image,
        user="1000:1000",
        capabilities=("terminal", "files"),
        ready_probe_argv=("/bin/sh", "-c", "echo ready"),
        mem_limit_mb=settings.lab_mem_limit_mb,
        cpu_limit=settings.lab_cpu_limit,
        pids_limit=settings.lab_pids_limit,
        network=settings.lab_network,
        # §7.3 read-only rootfs + writable tmpfs (ADR-001 records the mode=1777 deviation).
        tmpfs={
            "/home/student": "rw,size=32m,mode=1777",
            "/tmp": "rw,size=64m",
            "/run": "rw,size=16m",
        },
    ),
}


class UnknownProfile(Exception):
    def __init__(self, profile_id: str) -> None:
        super().__init__(f"unknown or unapproved environment profile: {profile_id}")
        self.profile_id = profile_id


def get_profile(profile_id: str) -> EnvironmentProfile:
    profile = PROFILES.get(profile_id)
    if not profile or not profile.approved:
        raise UnknownProfile(profile_id)
    return profile


def is_publishable(profile_id: str) -> bool:
    profile = PROFILES.get(profile_id)
    return bool(profile and profile.approved)
