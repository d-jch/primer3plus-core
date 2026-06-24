"""Shared constants, paths, and compiled regexes."""

import os
import re

# ---------------------------------------------------------------------------
# Paths — resolved relative to this file so the package works when
# installed via pip (data files ship inside primer3plus_core/).
# ---------------------------------------------------------------------------
CORE_DIR = os.path.dirname(os.path.abspath(__file__))

MISPRIMING_LIB_DIR = os.path.join(CORE_DIR, "mispriming_lib")
SETTINGS_FILES_DIR = os.path.join(CORE_DIR, "settings_files")

# ---------------------------------------------------------------------------
# Tunables
# ---------------------------------------------------------------------------
KILLTIME = 60          # seconds before primer3 / UNAFold / amplicon3 are killed
LOGP3RUNS = True       # log primer3 runs to disk
LOGIPANONYM = True     # anonymise IP addresses in log files

# ---------------------------------------------------------------------------
# Allowed upload extensions
# ---------------------------------------------------------------------------
ALLOWED_EXTENSIONS = {"json", "fa", "bed"}

# ---------------------------------------------------------------------------
# Regexes — Boulder-IO tag manipulation
# ---------------------------------------------------------------------------

# Strip PRIMER_THERMODYNAMIC_PARAMETERS_PATH line
RE_THERMO_PATH = re.compile(r"PRIMER_THERMODYNAMIC_PARAMETERS_PATH=[^\n]*\n")

# Mispriming library replacement
P3LIBFIX = "PRIMER_MISPRIMING_LIBRARY=" + os.path.join(MISPRIMING_LIB_DIR, "")
RE_LIB_PRIMER = re.compile(r"PRIMER_MISPRIMING_LIBRARY=")

P3LIBIFIX = "PRIMER_INTERNAL_MISHYB_LIBRARY=" + os.path.join(MISPRIMING_LIB_DIR, "")
RE_LIB_INTERNAL = re.compile(r"PRIMER_INTERNAL_MISHYB_LIBRARY=")

# Primer count extraction from output
RE_LEFT_COUNT = re.compile(r"PRIMER_LEFT_NUM_RETURNED=([^\n]*)\n")
RE_INTERNAL_COUNT = re.compile(r"PRIMER_INTERNAL_NUM_RETURNED=([^\n]*)\n")
RE_RIGHT_COUNT = re.compile(r"PRIMER_RIGHT_NUM_RETURNED=([^\n]*)\n")
