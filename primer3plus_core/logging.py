"""Run-logging helper (no Flask dependency).

The Flask layer passes *client_ip* and *user_agent* so this module never
imports ``request``.
"""

import datetime
import os
from ipaddress import ip_address
from typing import Optional

from .config import LOGP3RUNS, LOGIPANONYM


def anonymise_ip(raw_ip: str) -> str:
    """Zero-out the last octets of *raw_ip* (v4 last byte, v4 last 10 bytes)."""
    ip_bits = ip_address(raw_ip).packed
    mod = bytearray(ip_bits)
    if len(ip_bits) == 4:
        mod[3] = 0
    if len(ip_bits) == 16:
        for i in range(6, len(mod)):
            mod[i] = 0
    return str(ip_address(bytes(mod)))


def log_data(log_folder: str,
             prog: str, key: str, value: str, run_uuid: str,
             client_ip: Optional[str] = None,
             user_agent: Optional[str] = None,
             anonymise: bool = LOGIPANONYM) -> None:
    """Append one TSV line to the monthly log file.

    Parameters
    ----------
    log_folder : str
        Directory where log files are stored.
    prog, key, value, run_uuid : str
        The four data columns.
    client_ip : str or None
        Client IP as seen by the reverse proxy (X-Real-IP header).
    user_agent : str or None
        User-Agent header value.
    anonymise : bool
        Whether to zero-out trailing IP octets.
    """
    if not LOGP3RUNS:
        return

    now = datetime.datetime.now(datetime.UTC)
    line = now.strftime("%Y-%m-%dT%H:%M:%S")
    line += "\t" + prog + "\t" + key + "\t" + value + "\t" + run_uuid + "\t"

    if client_ip:
        if anonymise:
            line += anonymise_ip(client_ip)
        else:
            line += client_ip

    line += "\t\t"

    if user_agent:
        line += user_agent.replace("\t", " ")

    line += "\n"

    stat_file = os.path.join(log_folder, "p3_runs_" + now.strftime("%Y_%m") + ".log")
    with open(stat_file, "a") as f:
        f.write(line)
