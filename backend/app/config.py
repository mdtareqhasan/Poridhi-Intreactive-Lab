"""Runtime configuration. Values come from environment variables; no secrets in code."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path


def _env(name: str, default: str = "") -> str:
    """Read an env value with surrounding whitespace stripped.

    `KEY= value` (a space after `=`) is legal in a .env file and docker compose keeps
    that space inside the value - which turned a perfectly good API key into
    " HTTP 401" at the provider. Leading/trailing space is never meaningful here.
    """
    return (os.getenv(name, default) or "").strip()


class Settings:
    def __init__(self) -> None:
        self.app_env = os.getenv("APP_ENV", "development")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:////tmp/puku.db")
        self.session_secret = os.getenv("SESSION_SECRET", "dev-only-change-me")
        self.ai_provider = _env("AI_PROVIDER", "local")
        self.ai_api_key = _env("AI_API_KEY", "")
        # Primary provider (defaults: Gemini free tier via its OpenAI-compatible endpoint).
        # Endpoint + model stay env-configurable — the adapter is provider-independent.
        self.ai_base_url = _env(
            "AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        )
        self.ai_model = _env("AI_MODEL", "gemini-3.5-flash-lite")
        # Backup provider, tried when the primary fails (defaults: Groq free tier).
        self.ai_backup_api_key = _env("AI_BACKUP_API_KEY", "")
        self.ai_backup_base_url = _env(
            "AI_BACKUP_BASE_URL", "https://api.groq.com/openai/v1/chat/completions"
        )
        self.ai_backup_model = _env("AI_BACKUP_MODEL", "openai/gpt-oss-20b")
        self.ai_daily_token_budget = int(os.getenv("AI_DAILY_TOKEN_BUDGET", "200000"))
        self.lab_max_concurrent = int(os.getenv("LAB_MAX_CONCURRENT", "1"))
        # A session with no client contact for this long stops blocking other students'
        # "Activate" button: it is ended and its container removed before the 409 gate.
        self.stale_session_grace_min = int(os.getenv("SESSION_STALE_GRACE_MIN", "10"))
        self.lab_mem_limit_mb = int(os.getenv("LAB_MEM_LIMIT_MB", "1024"))
        self.lab_cpu_limit = float(os.getenv("LAB_CPU_LIMIT", "0.5"))
        # Headroom: the session container runs bash (PTY), the readiness probe and any
        # student pipelines; 256 exhausts quickly and bash then answers
        # "fork: retry: Resource temporarily unavailable" instead of a prompt.
        self.lab_pids_limit = int(os.getenv("LAB_PIDS_LIMIT", "512"))
        # Linux lab containers. MUST be an internal network: this is what denies them
        # outbound egress. `puku-net` (frontend <-> backend) is deliberately NOT internal
        # so the backend keeps GitHub import and AI provider access.
        self.lab_network = os.getenv("LAB_NETWORK", "puku-lab-net")
        # docker-basic labs attach here instead: nested pulls need egress, which the
        # internal lab network denies by design. Created non-internal on the host.
        self.docker_network = os.getenv("DOCKER_NETWORK", "puku-docker-net")
        self.lab_image = os.getenv("LAB_IMAGE", "puku-linux-basic:dev")
        self.docker_basic_image = os.getenv("DOCKER_BASIC_IMAGE", "puku-docker-basic:dev")
        # Optional GitHub token for the admin panel's repo importer (raises the API
        # rate limit from 60/h to 5000/h and lets it read private repos).
        self.github_token = _env("GITHUB_TOKEN", "")
        # Bootstrap admin account created on startup when it does not exist yet.
        # Leave ADMIN_EMAIL empty to disable. ADMIN_PASSWORD is only used for the first seed.
        self.admin_email = os.getenv("ADMIN_EMAIL", "").strip()
        self.admin_password = os.getenv("ADMIN_PASSWORD", "")
        self.session_duration_min_default = int(os.getenv("SESSION_DURATION_MIN", "60"))
        self.idle_timeout_min = int(os.getenv("SESSION_IDLE_TIMEOUT_MIN", "15"))
        self.reaper_tick_seconds = int(os.getenv("REAPER_TICK_SECONDS", "30"))
        self.spec_store = Path(os.getenv("SPEC_STORE", "/tmp/puku-spec-store"))
        self.content_root = Path(
            os.getenv("CONTENT_ROOT", str(Path(__file__).resolve().parents[2] / "content"))
        )
        self.log_level = os.getenv("LOG_LEVEL", "info")
        self.cookie_name = "puku_session"
        self.cookie_secure = self.app_env == "production"
        # Automation convenience: auto-create a user when nobody is signed in, so the
        # demo works before a login screen exists. Never true in production.
        self.demo_auto_login = os.getenv("DEMO_AUTO_LOGIN", "").strip().lower() in {"1", "true", "yes"}
        # Seed the sign-in card's demo accounts (student lab123 / admin admin123)
        # at startup. On by default outside production; demo deployments set
        # DEMO_SEED_ACCOUNTS=1 explicitly. Never overwrite an existing account.
        self.demo_seed_accounts = os.getenv("DEMO_SEED_ACCOUNTS", "").strip().lower() in {"1", "true", "yes"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
