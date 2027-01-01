"""Starts the Speech Worker: python -m speech_worker"""

from __future__ import annotations

import logging
import os
import signal
import socket
import threading

from common.config import load_settings
from common.storage import LocalObjectStorage

from .asr_adapter import AsrAdapter
from .job_runner import JobRunner


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s worker %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = load_settings()
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    asr = AsrAdapter(model_size=settings.asr_model)
    asr.load()  # load the model before the first job, not during it
    runner = JobRunner(settings.database_url, LocalObjectStorage(settings.storage_dir), asr,
                       lease_seconds=settings.lease_seconds, worker_id=f"{socket.gethostname()}-{os.getpid()}")
    logging.info("ready, model %s", asr.model_name)
    runner.run_forever(settings.poll_seconds, stop)


if __name__ == "__main__":
    main()
