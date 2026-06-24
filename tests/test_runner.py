"""Tests for runner.py — subprocess execution with fake Popen."""

import os
import tempfile
import pytest
from primer3plus_core.runner import (
    run_primer3,
    run_unafold,
    run_amplicon3,
    get_primer3_version,
    _run,
)
from primer3plus_core.models import RunError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class FakeProc:
    """Minimal subprocess-like object for testing."""
    def __init__(self, returncode=0, stderr_content=b""):
        self.returncode = returncode
        self._stderr_content = stderr_content
        self.killed = False

    def kill(self):
        self.killed = True

    def wait(self):
        pass

    def communicate(self):
        return (b"primer3_core 2.6.1\n", self._stderr_content)


def fake_popen_factory(returncode=0, raise_oserror=None, stderr_content=b""):
    """Return a callable that behaves like subprocess.Popen."""
    def fake_popen(args, stdout=None, stderr=None):
        if raise_oserror:
            raise raise_oserror
        proc = FakeProc(returncode=returncode, stderr_content=stderr_content)
        # If caller passes stderr_fh, write stderr_content to it
        if stderr and stderr_content:
            stderr.write(stderr_content.decode("utf-8", errors="replace"))
        return proc
    return fake_popen


def fake_popen_factory_timeout(returncode=0):
    """Return a popen whose proc.kill() is called immediately by watchdog.

    Simulates timeout by running _watchdog synchronously before wait().
    """
    from primer3plus_core.runner import _watchdog
    import threading

    class TimeoutProc(FakeProc):
        def __init__(self):
            super().__init__(returncode=returncode)
            self._killed = False

        def kill(self):
            self._killed = True
            self.killed = True

        def wait(self):
            # Simulate: the timer fires kill() during wait()
            _watchdog(self, {"timeout": False})  # sets timeout=True + kills
            # Real wait() would return after kill

    def fake_popen(args, stdout=None, stderr=None):
        return TimeoutProc()

    return fake_popen


# ---------------------------------------------------------------------------
# _run — low-level tests
# ---------------------------------------------------------------------------

class TestRunLowLevel:
    def test_enoent_custom_message(self):
        import errno as e
        with pytest.raises(RunError, match="Custom binary not found"):
            _run(["missing_bin"], None, None,
                 popen=fake_popen_factory(
                     raise_oserror=OSError(e.ENOENT, "")),
                 enoent_msg="Custom binary not found!")

    def test_oserror_custom_format(self):
        with pytest.raises(RunError, match="OSError 13 running"):
            _run(["bin"], None, None,
                 popen=fake_popen_factory(
                     raise_oserror=OSError(13, "denied")),
                 oserror_fmt="OSError {errno} running!")

    def test_success(self):
        res = _run(["bin"], None, None,
                    popen=fake_popen_factory(returncode=0))
        assert res["returncode"] == 0
        assert res["timeout"] is False


# ---------------------------------------------------------------------------
# run_primer3
# ---------------------------------------------------------------------------

class TestRunPrimer3:
    def test_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            infile = os.path.join(tmp, "in.txt")
            outfile = os.path.join(tmp, "out.txt")
            errfile = os.path.join(tmp, "err.txt")
            logfile = os.path.join(tmp, "log.txt")
            open(errfile, "w").close()
            with open(infile, "w") as f:
                f.write("SEQUENCE_ID=test\n")

            err = run_primer3(infile, outfile, errfile, logfile,
                             popen=fake_popen_factory(returncode=0))
            assert err == ""

    def test_enoent_raises_with_original_message(self):
        """Error message must match the original server.py exactly."""
        import errno as e
        with tempfile.TemporaryDirectory() as tmp:
            infile = os.path.join(tmp, "in.txt")
            open(infile, "w").close()
            logfile = os.path.join(tmp, "log.txt")
            errfile = os.path.join(tmp, "err.txt")
            open(errfile, "w").close()
            with pytest.raises(RunError) as exc_info:
                run_primer3(infile, "out", errfile, logfile,
                           popen=fake_popen_factory(
                                 raise_oserror=OSError(e.ENOENT, "")))
            assert exc_info.value.title == "Binary ./primer3core not found!"

    def test_other_oserror_with_original_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            infile = os.path.join(tmp, "in.txt")
            open(infile, "w").close()
            logfile = os.path.join(tmp, "log.txt")
            errfile = os.path.join(tmp, "err.txt")
            open(errfile, "w").close()
            with pytest.raises(RunError) as exc_info:
                run_primer3(infile, "out", errfile, logfile,
                           popen=fake_popen_factory(
                                 raise_oserror=OSError(13, "denied")))
            assert exc_info.value.title == "OSError 13 running binary ./primer3core!"

    def test_timeout_returns_error_message(self):
        """When timeout fires and returncode != 100, return timeout error."""
        from unittest.mock import patch, MagicMock

        with tempfile.TemporaryDirectory() as tmp:
            infile = os.path.join(tmp, "in.txt")
            open(infile, "w").close()
            logfile = os.path.join(tmp, "log.txt")
            errfile = os.path.join(tmp, "err.txt")
            open(errfile, "w").close()

            # Make Timer fire the callback synchronously
            class SyncTimer:
                def __init__(self, interval, func, args=(), kwargs=None):
                    self._func = func
                    self._args = args
                    self._kwargs = kwargs or {}
                def start(self):
                    self._func(*self._args, **self._kwargs)
                def cancel(self):
                    pass

            with patch("primer3plus_core.runner.threading.Timer", SyncTimer):
                err = run_primer3(infile, "out", errfile, logfile,
                                 popen=fake_popen_factory(returncode=-9))
                assert "teminated due to long runtime" in err

    def test_timeout_returncode_100_no_error(self):
        """When returncode == 100, primer3 considers it a valid timeout
        and no error should be returned."""
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            infile = os.path.join(tmp, "in.txt")
            open(infile, "w").close()
            logfile = os.path.join(tmp, "log.txt")
            errfile = os.path.join(tmp, "err.txt")
            open(errfile, "w").close()

            class SyncTimer:
                def __init__(self, interval, func, args=(), kwargs=None):
                    self._func = func
                    self._args = args
                    self._kwargs = kwargs or {}
                def start(self):
                    self._func(*self._args, **self._kwargs)
                def cancel(self):
                    pass

            with patch("primer3plus_core.runner.threading.Timer", SyncTimer):
                err = run_primer3(infile, "out", errfile, logfile,
                                 popen=fake_popen_factory(returncode=100))
                assert err == ""

    def test_stderr_content_appended(self):
        """When errfile has content after run, it is appended as 'Runerror: ...'."""
        with tempfile.TemporaryDirectory() as tmp:
            infile = os.path.join(tmp, "in.txt")
            open(infile, "w").close()
            logfile = os.path.join(tmp, "log.txt")
            errfile = os.path.join(tmp, "err.txt")

            # Use a popen that writes stderr content during the call
            def popen_with_stderr(args, stdout=None, stderr=None):
                if stderr:
                    stderr.write("some warning\n")
                return FakeProc(returncode=0)

            err = run_primer3(infile, "out", errfile, logfile,
                             popen=popen_with_stderr)
            assert "Runerror:" in err
            assert "some warning" in err


# ---------------------------------------------------------------------------
# run_amplicon3
# ---------------------------------------------------------------------------

class TestRunAmplicon3:
    def test_success_with_temp(self):
        with tempfile.TemporaryDirectory() as tmp:
            logfile = os.path.join(tmp, "a3_out.txt")
            errfile = os.path.join(tmp, "a3_err.txt")
            open(errfile, "w").close()

            dat = {
                "seq": "A" * 40, "mv": "50", "dv": "1.5", "dntp": "0.6",
                "dmso": "0", "fact": "0.6", "form": "0",
                "tp": "1", "sal": "1", "mf": "1", "temp": "-10.0",
            }
            err = run_amplicon3(dat, logfile, errfile,
                              popen=fake_popen_factory())
            assert err == ""

    def test_success_with_fs(self):
        with tempfile.TemporaryDirectory() as tmp:
            logfile = os.path.join(tmp, "a3_out.txt")
            errfile = os.path.join(tmp, "a3_err.txt")
            open(errfile, "w").close()

            dat = {
                "seq": "A" * 40, "mv": "50", "dv": "1.5", "dntp": "0.6",
                "dmso": "0", "fact": "0.6", "form": "0",
                "tp": "1", "sal": "1", "mf": "1", "temp": "55.0",
            }
            err = run_amplicon3(dat, logfile, errfile,
                              popen=fake_popen_factory())
            assert err == ""

    def test_enoent_with_original_message(self):
        import errno as e
        with tempfile.TemporaryDirectory() as tmp:
            logfile = os.path.join(tmp, "a3_out.txt")
            errfile = os.path.join(tmp, "a3_err.txt")
            open(errfile, "w").close()

            dat = {
                "seq": "A" * 40, "mv": "50", "dv": "1.5", "dntp": "0.6",
                "dmso": "0", "fact": "0.6", "form": "0",
                "tp": "1", "sal": "1", "mf": "1", "temp": "-10.0",
            }
            with pytest.raises(RunError) as exc_info:
                run_amplicon3(dat, logfile, errfile,
                             popen=fake_popen_factory(
                                 raise_oserror=OSError(e.ENOENT, "")))
            assert exc_info.value.title == "Amplicon3 Binary not found!"

    def test_oserror_with_original_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            logfile = os.path.join(tmp, "a3_out.txt")
            errfile = os.path.join(tmp, "a3_err.txt")
            open(errfile, "w").close()

            dat = {
                "seq": "A" * 40, "mv": "50", "dv": "1.5", "dntp": "0.6",
                "dmso": "0", "fact": "0.6", "form": "0",
                "tp": "1", "sal": "1", "mf": "1", "temp": "-10.0",
            }
            with pytest.raises(RunError) as exc_info:
                run_amplicon3(dat, logfile, errfile,
                             popen=fake_popen_factory(
                                 raise_oserror=OSError(13, "denied")))
            assert exc_info.value.title == "OSError 13 running binary ./hybrid-ss-min!"


# ---------------------------------------------------------------------------
# run_unafold
# ---------------------------------------------------------------------------

class TestRunUnafold:
    def test_enoent_with_original_message(self):
        import errno as e
        with tempfile.TemporaryDirectory() as tmp:
            logfile = os.path.join(tmp, "un_out.txt")
            errfile = os.path.join(tmp, "un_err.txt")
            open(errfile, "w").close()
            # Need a seqfile that exists for the command args
            seqfile = os.path.join(tmp, "seq.txt")
            open(seqfile, "w").close()

            with pytest.raises(RunError) as exc_info:
                run_unafold(seqfile, 50.0, 1.5, 52.0, logfile, errfile,
                           popen=fake_popen_factory(
                               raise_oserror=OSError(e.ENOENT, "")))
            assert exc_info.value.title == "UNAFold Binary not found! Try server www.primer3plus.com"

    def test_oserror_with_original_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            logfile = os.path.join(tmp, "un_out.txt")
            errfile = os.path.join(tmp, "un_err.txt")
            open(errfile, "w").close()
            seqfile = os.path.join(tmp, "seq.txt")
            open(seqfile, "w").close()

            with pytest.raises(RunError) as exc_info:
                run_unafold(seqfile, 50.0, 1.5, 52.0, logfile, errfile,
                           popen=fake_popen_factory(
                               raise_oserror=OSError(13, "denied")))
            assert exc_info.value.title == "OSError 13 running binary ./hybrid-ss-min!"


# ---------------------------------------------------------------------------
# get_primer3_version
# ---------------------------------------------------------------------------

class TestGetPrimer3Version:
    def test_success(self):
        ver = get_primer3_version(popen=fake_popen_factory())
        assert "primer3_core" in ver

    def test_enoent(self):
        import errno as e
        ver = get_primer3_version(
            popen=fake_popen_factory(raise_oserror=OSError(e.ENOENT, "")))
        assert "not found" in ver
