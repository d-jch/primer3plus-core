"""Subprocess runners for primer3_core, hybrid-ss-min (UNAFold), amplicon3_core.

All runners accept an injectable *popen* callable so tests can substitute a
fake.  The default is ``subprocess.Popen``.
"""

import errno
import threading
from subprocess import Popen, PIPE
from typing import Callable, Optional

from .config import KILLTIME
from .models import RunError


# ---------------------------------------------------------------------------
# Shared watchdog
# ---------------------------------------------------------------------------

def _watchdog(proc, stat):
    """Kill *proc* on timeout and record in *stat*."""
    stat["timeout"] = True
    proc.kill()


def _run(args: list, stdout_fh, stderr_fh, popen: Callable = Popen,
         enoent_msg: str = "", oserror_fmt: str = "") -> dict:
    """Run *args* as a subprocess with a watchdog timer.

    Returns ``{"returncode": int, "timeout": bool}``.
    Raises ``RunError`` on ENOENT or unexpected OSError.

    *enoent_msg* / *oserror_fmt* override the default error messages.
    ``oserror_fmt`` must contain ``{errno}`` as a format placeholder.
    """
    stat = {"timeout": False}
    try:
        proc = popen(args, stdout=stdout_fh, stderr=stderr_fh)
        timer = threading.Timer(KILLTIME, _watchdog, (proc, stat))
        timer.start()
        proc.wait()
        timer.cancel()
    except OSError as e:
        if e.errno == errno.ENOENT:
            msg = enoent_msg or ("Binary " + args[0] + " not found!")
            raise RunError(title=msg)
        fmt = oserror_fmt or ("OSError {errno} running binary " + args[0] + "!")
        raise RunError(title=fmt.format(errno=e.errno))

    return {"returncode": proc.returncode, "timeout": stat["timeout"]}


# ---------------------------------------------------------------------------
# primer3_core
# ---------------------------------------------------------------------------

def run_primer3(infile: str, outfile: str, errfile: str,
               logfile: str, popen: Callable = Popen) -> str:
    """Execute ``primer3_core`` and return the combined error string.

    Side-effects: writes to *outfile*, *errfile*, *logfile*.
    """
    p3_args = ["primer3_core", "--strict_tags",
               "--output=" + outfile, "--error=" + errfile, infile]

    error_str = ""
    with open(logfile, "w") as log:
        with open(errfile, "w") as err:
            res = _run(p3_args, log, err, popen=popen,
                       enoent_msg="Binary ./primer3core not found!",
                       oserror_fmt="OSError {errno} running binary ./primer3core!")
            if res["timeout"] and res["returncode"] != 100:
                error_str = ("Error: Primer3 was teminated due to long runtime "
                             "of more than " + str(KILLTIME) + " seconds!")

    # Append any stderr content
    try:
        with open(errfile, "r") as f:
            err_info = f.read()
        if err_info:
            if error_str:
                error_str += ";"
            error_str += "Runerror: " + err_info
    except OSError:
        pass

    return error_str


# ---------------------------------------------------------------------------
# hybrid-ss-min (UNAFold)
# ---------------------------------------------------------------------------

def run_unafold(seqfile: str, dat_mv: float, dat_dv: float, dat_temp: float,
                logfile: str, errfile: str,
                popen: Callable = Popen) -> str:
    """Execute ``hybrid-ss-min`` and return the combined error string.

    *dat_mv* / *dat_dv* are in **mM** (caller converts to M before passing).
    """
    args = [
        "hybrid-ss-min", seqfile,
        "-n", "DNA",
        "-N", str(dat_mv / 1000.0),
        "-M", str(dat_dv / 1000.0),
        "-t", str(dat_temp),
        "-T", str(dat_temp),
        "-o", seqfile,
    ]

    error_str = ""
    with open(logfile, "w") as log:
        with open(errfile, "w") as err:
            res = _run(args, log, err, popen=popen,
                       enoent_msg="UNAFold Binary not found! Try server www.primer3plus.com",
                       oserror_fmt="OSError {errno} running binary ./hybrid-ss-min!")
            if res["timeout"] and res["returncode"] != 100:
                error_str = ("Error: UNAFold was teminated due to long runtime "
                             "of more than " + str(KILLTIME) + " seconds!")

    # Append stderr
    try:
        with open(errfile, "r") as f:
            err_info = f.read()
        if err_info:
            if error_str:
                error_str += ";"
            error_str += "Runerror: " + err_info
    except OSError:
        pass

    return error_str


# ---------------------------------------------------------------------------
# amplicon3_core
# ---------------------------------------------------------------------------

def run_amplicon3(dat: dict, logfile: str, errfile: str,
                  popen: Callable = Popen) -> str:
    """Execute ``amplicon3_core`` and return the combined error string.

    *dat* is the dict returned by ``boulder.parse_amplicon3_input``.
    """
    dat_out = "2"
    if dat["mf"] == "0":
        dat_out = "1"

    temp = float(dat["temp"])
    if temp < 0.0:
        args = [
            "amplicon3_core",
            "-mv", str(float(dat["mv"])),
            "-dv", str(float(dat["dv"])),
            "-n",  str(float(dat["dntp"])),
            "-dmso", str(float(dat["dmso"])),
            "-dmso_fact", str(float(dat["fact"])),
            "-formamid", str(float(dat["form"])),
            "-tp", str(int(dat["tp"])),
            "-sc", str(int(dat["sal"])),
            "-mf", str(int(dat["mf"])),
            "-o", dat_out,
            dat["seq"],
        ]
    else:
        args = [
            "amplicon3_core",
            "-fs", str(temp),
            "-tp", str(int(dat["tp"])),
            "-sc", str(int(dat["sal"])),
            "-mf", str(int(dat["mf"])),
            "-o", dat_out,
            dat["seq"],
        ]

    error_str = ""
    with open(logfile, "w") as log:
        with open(errfile, "w") as err:
            res = _run(args, log, err, popen=popen,
                       enoent_msg="Amplicon3 Binary not found!",
                       oserror_fmt="OSError {errno} running binary ./hybrid-ss-min!")
            if res["timeout"] and res["returncode"] != 100:
                error_str = ("Error: Amplicon3 was teminated due to long runtime "
                             "of more than " + str(KILLTIME) + " seconds!")

    # Append stderr
    try:
        with open(errfile, "r") as f:
            err_info = f.read()
        if err_info:
            if error_str:
                error_str += ";"
            error_str += err_info
    except OSError:
        pass

    return error_str


# ---------------------------------------------------------------------------
# primer3 version
# ---------------------------------------------------------------------------

def get_primer3_version(popen: Callable = Popen) -> str:
    """Return the output of ``primer3_core -about``, or an error message."""
    try:
        proc = popen(["primer3_core", "-about"], stdout=PIPE)
        output, _ = proc.communicate()
        proc.wait()
    except OSError as e:
        if e.errno == errno.ENOENT:
            return "Binary ./primer3core not found!"
        return "OSError " + str(e.errno) + " running binary ./primer3core!"
    if proc.returncode != 0:
        return "Error in running Primer3Plus!"
    return output.decode("utf-8", errors="replace") if isinstance(output, bytes) else output


# ---------------------------------------------------------------------------
# statistics (logSum.py)
# ---------------------------------------------------------------------------

def run_statistics(log_folder: str, popen: Callable = Popen) -> str:
    """Execute logSum.py and return any error string, or '' on success."""
    import os
    args = ["python3", "logSum.py"]
    stat = {"timeout": False}
    try:
        proc = popen(args)
        timer = threading.Timer(KILLTIME, _watchdog, (proc, stat))
        timer.start()
        proc.wait()
        timer.cancel()
        if stat["timeout"] and proc.returncode != 100:
            return ("Error: Statistics calculation was teminated due to long "
                    "runtime of more than " + str(KILLTIME) + " seconds!")
    except OSError as e:
        if e.errno == errno.ENOENT:
            return "Binary ./logSum.py not found!"
        return "OSError " + str(e.errno) + " running binary ./logSum.py!"
    return ""
