"""Settings file access (no Flask dependency)."""

import os
from typing import Optional

from .config import SETTINGS_FILES_DIR


def get_settings_path(filename: str) -> Optional[str]:
    """Return the absolute path to a settings file, or None if not found.

    Applies werkzeug-style ``secure_filename`` sanitisation to prevent
    directory traversal.
    """
    # Minimal secure_filename equivalent — strip path components
    safe = os.path.basename(filename).replace("\\", "/").split("/")[-1]
    if not safe:
        return None
    full = os.path.join(SETTINGS_FILES_DIR, safe)
    if os.path.isfile(full):
        return full
    return None


def load_default_settings() -> str:
    """Return the raw text of default_settings.json."""
    path = os.path.join(SETTINGS_FILES_DIR, "default_settings.json")
    with open(path, "r") as f:
        return f.read()
