"""UUID validation, work-directory management, and file-path helpers."""

import os
import re
import uuid

from .config import ALLOWED_EXTENSIONS

# ---------------------------------------------------------------------------
# UUID
# ---------------------------------------------------------------------------
_UUID_RE = re.compile(
    r"(^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"
    r"-{0,1}([ap]{0,1})([cj]{0,1})$"
)


def is_valid_uuid(s: str) -> bool:
    return _UUID_RE.match(s) is not None


def new_uuid() -> str:
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def work_dir(upload_folder: str, uuidstr: str) -> str:
    """Return (and create) the per-UUID sub-folder under *upload_folder*."""
    sf = os.path.join(upload_folder, uuidstr[0:2])
    os.makedirs(sf, exist_ok=True)
    return sf


def ensure_log_dir(log_folder: str) -> None:
    os.makedirs(log_folder, exist_ok=True)


# ---------------------------------------------------------------------------
# Canonical file-name builders
# ---------------------------------------------------------------------------

def input_path(sf: str, uuidstr: str, prefix: str = "p3p") -> str:
    return os.path.join(sf, f"{prefix}_{uuidstr}_input.txt")


def output_path(sf: str, uuidstr: str, prefix: str = "p3p") -> str:
    return os.path.join(sf, f"{prefix}_{uuidstr}_output.txt")


def error_path(sf: str, uuidstr: str, prefix: str = "p3p") -> str:
    return os.path.join(sf, f"{prefix}_{uuidstr}_error.txt")


def log_path(sf: str, uuidstr: str, prefix: str = "p3p") -> str:
    return os.path.join(sf, f"{prefix}_{uuidstr}.log")


def stderr_path(sf: str, uuidstr: str, prefix: str = "p3p") -> str:
    return os.path.join(sf, f"{prefix}_{uuidstr}.err")


def upload_path(sf: str, uuidstr: str) -> str:
    return os.path.join(sf, f"p3p_{uuidstr}_upload.txt")


def bed_path(sf: str, uuidstr: str) -> str:
    return os.path.join(sf, f"p3p_{uuidstr}.bed")
