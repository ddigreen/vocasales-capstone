"""Test setup: a real PostgreSQL database for each test process and an API client for each role.

Set VOCASALES_TEST_DATABASE_URL to use a running server (CI does). Otherwise a temporary PostgreSQL
is created with initdb and removed after the tests.
"""

import math
import os
import shutil
import socket
import struct
import subprocess
import sys
import uuid
import wave
from dataclasses import replace
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src" / "worker")]

from fastapi.testclient import TestClient  # noqa: E402
from speech_worker.asr_adapter import Segment, Transcript, validate_segments  # noqa: E402
from speech_worker.job_runner import JobRunner  # noqa: E402

from api.auth.security import hash_password  # noqa: E402
from api.main import create_app  # noqa: E402
from common.config import load_settings  # noqa: E402
from common.db import connect, migrate  # noqa: E402
from common.storage import LocalObjectStorage  # noqa: E402

PASSWORD = "test-only-password"
USERS = {
    "arman": ("Team A", "representative"), "dana": ("Team A", "representative"), "saule": ("Team A", "manager"),
    "timur": ("Team A", "analyst"), "olga": ("Team A", "administrator"),
    "ilyas": ("Team B", "representative"), "manager_b": ("Team B", "manager"), "admin_b": ("Team B", "administrator"),
}


@pytest.fixture(scope="session")
def server_url(tmp_path_factory):
    given = os.environ.get("VOCASALES_TEST_DATABASE_URL")
    if given:
        yield given
        return
    if not shutil.which("initdb"):
        pytest.skip("PostgreSQL is not installed and VOCASALES_TEST_DATABASE_URL is not set")
    data = tmp_path_factory.mktemp("pg") / "data"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    subprocess.run(["initdb", "-D", data, "-U", "test", "--auth=trust", "-E", "UTF8", "--locale=C", "-N"],
                   check=True, stdout=subprocess.DEVNULL)
    options = f"-p {port} -c listen_addresses=127.0.0.1 -c unix_socket_directories='' -c fsync=off"
    subprocess.run(["pg_ctl", "-D", data, "-l", data / "log", "-w", "-o", options, "start"], check=True,
                   stdout=subprocess.DEVNULL)
    yield f"postgresql://test@127.0.0.1:{port}/postgres"
    subprocess.run(["pg_ctl", "-D", data, "-m", "immediate", "stop"], stdout=subprocess.DEVNULL)


@pytest.fixture(scope="session")
def password_hash():
    return hash_password(PASSWORD)


@pytest.fixture
def settings(server_url, password_hash, tmp_path):
    name = f"t_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(server_url, autocommit=True) as admin:
        admin.execute(f"CREATE DATABASE {name}")
    url = server_url.rsplit("/", 1)[0] + f"/{name}"
    migrate(url)
    with connect(url) as conn:
        conn.execute("INSERT INTO teams (name) VALUES ('Team A'), ('Team B')")
        for user, (team, role) in USERS.items():
            conn.execute("INSERT INTO users (team_id, email, full_name, role, password_hash) "
                         "SELECT team_id, %s, %s, %s, %s FROM teams WHERE name = %s",
                         (f"{user}@example.test", user, role, password_hash, team))
    yield replace(load_settings(), database_url=url, storage_dir=tmp_path / "storage", web_dist=tmp_path / "none",
                  demo_mode=False, lease_seconds=60)
    with psycopg.connect(server_url, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE {name} WITH (FORCE)")


@pytest.fixture
def app(settings):
    app = create_app(settings)
    with TestClient(app):  # runs startup and shutdown
        yield app


@pytest.fixture
def sign_in(app):
    def _sign_in(user):
        client = TestClient(app, headers={"X-Requested-With": "vocasales"})
        response = client.post("/api/auth/login", json={"email": f"{user}@example.test", "password": PASSWORD})
        assert response.status_code == 204
        return client
    return _sign_in


@pytest.fixture
def db(settings):
    def query(sql, *params):
        with connect(settings.database_url) as conn:
            cur = conn.execute(sql, params or None)
            return cur.fetchall() if cur.description else None
    return query


def deals_csv(rows):
    header = "deal_id,representative,outcome,amount,currency,close_date"
    return "\n".join([header, *(",".join(map(str, r)) for r in rows)]).encode()


def wav_bytes(seconds=2.0, rate=8000):
    out = BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(i / 9))) for i in range(int(seconds * rate))))
    return out.getvalue()


@pytest.fixture
def deals(sign_in):
    """D-1 and D-2 belong to arman, D-3 to dana (Team A); B-1 belongs to ilyas (Team B)."""
    team_a = [("D-1", "arman@example.test", "lost", 1000, "KZT", "2026-12-01"),
              ("D-2", "arman@example.test", "won", 2000, "KZT", "2026-12-02"),
              ("D-3", "dana@example.test", "lost", 3000, "KZT", "2026-12-03")]
    for user, rows in (("saule", team_a), ("manager_b", [("B-1", "ilyas@example.test", "lost", 1, "KZT", "2026-12-01")])):
        response = sign_in(user).post("/api/deals/import", files={"file": ("d.csv", deals_csv(rows))})
        assert response.status_code == 200, response.text


@pytest.fixture
def upload(sign_in, deals):
    def _upload(user="arman", audio=None, file_name="call.wav", **changes):
        data = {"deal_id": "D-1", "recording_id": uuid.uuid4().hex, "language": "ru", "consent_ref": "form 1",
                "recorded_at": datetime(2026, 11, 30, 10, tzinfo=timezone.utc).isoformat(), **changes}
        return sign_in(user).post("/api/calls", data=data, files={"file": (file_name, audio or wav_bytes(), "audio/wav")})
    return _upload


class FakeAsr:
    """Stands in for Whisper, so queue and review tests are fast and always get the same text."""

    model_name = "fake"

    def __init__(self, *texts, errors=0):
        self.texts = texts or ("Добрый день.", "Для нас это слишком дорого.", "Отправьте договор до пятницы.")
        self.errors = errors
        self.calls = 0
        self.during = None

    def transcribe(self, path, language=None, on_progress=None):
        self.calls += 1
        self.language = language
        if self.during:
            self.during()
        if self.calls <= self.errors:
            raise RuntimeError(f"model error {self.calls}")
        duration = 2.0
        step = duration / len(self.texts)
        segments = [Segment(round(i * step, 2), round((i + 1) * step, 2), t) for i, t in enumerate(self.texts)]
        return Transcript(language or "ru", 1.0, duration, validate_segments(segments, duration), "fake", 0.5)


@pytest.fixture
def worker(settings):
    def _worker(asr=None, **options):
        return JobRunner(settings.database_url, LocalObjectStorage(settings.storage_dir), asr or FakeAsr(),
                         lease_seconds=options.pop("lease_seconds", 60), retry_delay_seconds=0, **options)
    return _worker


@pytest.fixture
def processed_call(upload, worker):
    """Uploads one call, runs the worker and returns the call id."""
    def _processed(*texts, **changes):
        response = upload(**changes)
        assert response.status_code == 202, response.text
        assert worker(FakeAsr(*texts)).run_once()
        return response.json()["call_id"]
    return _processed
