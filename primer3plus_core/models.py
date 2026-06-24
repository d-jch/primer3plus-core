"""Data types for primer3plus_core."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RunPrimer3Result:
    """Outcome of a primer3_core invocation."""
    output: str          # full Boulder-IO output text (with P3P_UUID / P3P_ERROR appended)
    uuid: str
    error: str = ""      # combined error string (empty on success)
    primer_count: int = 0


@dataclass
class RunPrefoldResult:
    """Outcome of a UNAFold (hybrid-ss-min) invocation."""
    output: str          # accumulated output text
    uuid: str
    error: str = ""
    delta_g: Optional[str] = None
    excluded_region: str = ""


@dataclass
class RunAmplicon3Result:
    """Outcome of an amplicon3_core invocation."""
    output: str
    uuid: str
    error: str = ""


class RunError(Exception):
    """Raised when a runner encounters a fatal OS/subprocess error."""

    def __init__(self, title: str, status_code: int = 400):
        super().__init__(title)
        self.title = title
        self.status_code = status_code
