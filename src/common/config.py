"""Settings read from environment variables. Defaults suit the local demo (see README)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    database_url: str
    storage_dir: Path
    web_dist: Path
    demo_mode: bool
    cookie_secure: bool
    session_hours: int
    max_upload_bytes: int
    max_duration_s: float
    asr_model: str
    poll_seconds: float
    lease_seconds: float


def load_settings() -> Settings:
    env = os.environ
    return Settings(
        database_url=env.get("VOCASALES_DATABASE_URL", "postgresql://vocasales@127.0.0.1:55432/vocasales"),
        storage_dir=Path(env.get("VOCASALES_STORAGE_DIR", ROOT / ".local" / "storage")),
        web_dist=Path(env.get("VOCASALES_WEB_DIST", ROOT / "src" / "web" / "dist")),
        demo_mode=env.get("VOCASALES_DEMO", "0") == "1",
        cookie_secure=env.get("VOCASALES_COOKIE_SECURE", "0") == "1",
        session_hours=int(env.get("VOCASALES_SESSION_HOURS", "12")),
        max_upload_bytes=int(env.get("VOCASALES_MAX_UPLOAD_MB", "50")) * 1024 * 1024,
        max_duration_s=float(env.get("VOCASALES_MAX_DURATION_MIN", "30")) * 60,
        asr_model=env.get("VOCASALES_ASR_MODEL", "small"),
        poll_seconds=float(env.get("VOCASALES_POLL_SECONDS", "2")),
        lease_seconds=float(env.get("VOCASALES_LEASE_SECONDS", "60")),
    )
