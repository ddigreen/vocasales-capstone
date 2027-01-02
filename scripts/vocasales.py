"""Runs VocaSales on one computer.

    python scripts/vocasales.py up              start PostgreSQL, the API Service and the Speech Worker
    python scripts/vocasales.py up --no-worker  start without the Speech Worker
    python scripts/vocasales.py worker          start only the Speech Worker
    python scripts/vocasales.py seed            load the demo deals, calls and reviews (run `up` first)
    python scripts/vocasales.py reset           delete the local demo database and audio

Without VOCASALES_DATABASE_URL the script keeps its own PostgreSQL in .local/pg on port 55432. It listens
only on this computer and does not touch any other PostgreSQL server.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
PG_DATA = LOCAL / "pg"
PG_PORT = "55432"
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src" / "worker")]


def pg_tool(name: str) -> str:
    found = shutil.which(name)
    if not found:
        sys.exit(f"'{name}' was not found. Install PostgreSQL 14 or newer, or run `docker compose up -d` and set "
                 "VOCASALES_DATABASE_URL (see README).")
    return found


def start_postgres() -> None:
    if os.environ.get("VOCASALES_DATABASE_URL"):
        return
    if not (PG_DATA / "PG_VERSION").exists():
        PG_DATA.mkdir(parents=True, exist_ok=True)
        # Password-free access is acceptable here: the server listens only on the loopback address.
        subprocess.run([pg_tool("initdb"), "-D", str(PG_DATA), "-U", "vocasales", "--auth=trust", "-E", "UTF8",
                        "--locale=C"], check=True, stdout=subprocess.DEVNULL)
    running = subprocess.run([pg_tool("pg_ctl"), "-D", str(PG_DATA), "status"], stdout=subprocess.DEVNULL).returncode == 0
    if not running:
        subprocess.run([pg_tool("pg_ctl"), "-D", str(PG_DATA), "-l", str(LOCAL / "postgres.log"), "-w", "-o",
                        f"-p {PG_PORT} -c listen_addresses=127.0.0.1 -c unix_socket_directories=''", "start"],
                       check=True, stdout=subprocess.DEVNULL)
    import psycopg

    with psycopg.connect(f"postgresql://vocasales@127.0.0.1:{PG_PORT}/postgres", autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = 'vocasales'").fetchone():
            conn.execute("CREATE DATABASE vocasales")


def stop_postgres() -> None:
    if (PG_DATA / "postmaster.pid").exists():
        subprocess.run([pg_tool("pg_ctl"), "-D", str(PG_DATA), "-m", "fast", "stop"], stdout=subprocess.DEVNULL)


def create_demo_users() -> None:
    from api.auth.security import hash_password
    from common.config import load_settings
    from common.db import connect, migrate

    url = load_settings().database_url
    migrate(url)
    demo = json.loads((ROOT / "demo" / "users.json").read_text(encoding="utf-8"))
    with connect(url) as conn:
        for team in demo["teams"]:
            conn.execute("INSERT INTO teams (name) VALUES (%s) ON CONFLICT DO NOTHING", (team["name"],))
            for user in team["users"]:
                if conn.execute("SELECT 1 FROM users WHERE email = %s", (user["email"],)).fetchone():
                    continue
                conn.execute("INSERT INTO users (team_id, email, full_name, role, password_hash, is_demo) "
                             "SELECT team_id, %s, %s, %s, %s, true FROM teams WHERE name = %s",
                             (user["email"], user["full_name"], user["role"], hash_password(demo["password"]), team["name"]))


def build_web() -> None:
    web = ROOT / "src" / "web"
    dist = web / "dist" / "index.html"
    sources = [p for folder in ("src", "public") for p in (web / folder).rglob("*") if p.is_file()] + [web / "index.html"]
    if dist.exists() and dist.stat().st_mtime >= max(p.stat().st_mtime for p in sources):
        return
    npm = shutil.which("npm") or sys.exit("npm was not found. Install Node.js 20 or newer.")
    if not (web / "node_modules").exists():
        subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=web, check=True)
    subprocess.run([npm, "run", "build"], cwd=web, check=True)


def process_env() -> dict[str, str]:
    path = os.pathsep.join([str(ROOT / "src"), str(ROOT / "src" / "worker")])
    return {"VOCASALES_DEMO": "1", **os.environ, "PYTHONPATH": path}


def worker_command() -> list[str]:
    return [sys.executable, "-m", "speech_worker"]


def up(port: int, with_worker: bool) -> None:
    LOCAL.mkdir(exist_ok=True)
    build_web()
    start_postgres()
    create_demo_users()
    children = [subprocess.Popen([sys.executable, "-m", "uvicorn", "api.main:create_app", "--factory", "--host",
                                  "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                                 cwd=ROOT, env=process_env())]
    if with_worker:
        children.append(subprocess.Popen(worker_command(), cwd=ROOT, env=process_env()))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1)
                break
            except OSError:
                if children[0].poll() is not None:
                    sys.exit("The API Service did not start. See the message above.")
                time.sleep(0.5)
        print(f"\nVocaSales is running: http://localhost:{port}\nStop it with Ctrl+C.\n", flush=True)
        while children[0].poll() is None:  # the site keeps working when only the worker stops (ADR-002)
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            child.wait(timeout=30)
        stop_postgres()


def reset(assume_yes: bool) -> None:
    targets = [p for p in (PG_DATA, LOCAL / "storage") if p.exists()]
    if not targets:
        print("There is no local demo data.")
        return
    print("This deletes the local demo database and uploaded audio:")
    for target in targets:
        print(f"  {target}")
    if not assume_yes and input("Type 'yes' to delete: ").strip() != "yes":
        print("Nothing was deleted.")
        return
    stop_postgres()
    for target in targets:
        shutil.rmtree(target)
    print("Deleted. The next `up` starts with an empty database.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    up_parser = commands.add_parser("up")
    up_parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    up_parser.add_argument("--no-worker", action="store_true")
    commands.add_parser("worker")
    seed_parser = commands.add_parser("seed")
    seed_parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    commands.add_parser("reset").add_argument("--yes", action="store_true")
    args = parser.parse_args()
    if args.command == "up":
        up(args.port, not args.no_worker)
    elif args.command == "worker":
        sys.exit(subprocess.call(worker_command(), cwd=ROOT, env=process_env()))
    elif args.command == "seed":
        from seed_demo import seed

        seed(f"http://127.0.0.1:{args.port}")
    else:
        reset(args.yes)


if __name__ == "__main__":
    main()
