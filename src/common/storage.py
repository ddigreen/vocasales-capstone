"""Object Storage interface. The prototype keeps audio in a private local folder.

Architecture D2 plans S3-compatible storage. Both sides use only these four methods, so the S3
version (BL-19) replaces this class without changes in the API Service or the Speech Worker.
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import BinaryIO

_KEY = re.compile(r"^[a-z0-9-]+/[a-z0-9-]+\.(wav|mp3)$")


class LocalObjectStorage:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        os.chmod(self.root, 0o700)

    def path(self, key: str) -> Path:
        if not _KEY.match(key):
            raise ValueError("invalid storage key")
        return self.root / key

    def put(self, key: str, source: BinaryIO) -> None:
        target = self.path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(target.suffix + ".part")
        with open(partial, "wb") as out:
            shutil.copyfileobj(source, out, 1024 * 1024)
        os.chmod(partial, 0o600)
        partial.replace(target)

    def exists(self, key: str) -> bool:
        return self.path(key).exists()

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)
