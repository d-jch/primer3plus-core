"""Tests for logging.py — run-logging helper."""

import os
import tempfile
from primer3plus_core.logging import anonymise_ip, log_data


class TestAnonymiseIp:
    def test_ipv4(self):
        result = anonymise_ip("192.168.1.100")
        assert result == "192.168.1.0"

    def test_ipv6(self):
        result = anonymise_ip("2001:db8::1")
        # After zeroing bytes 6-15, result collapses to prefix
        assert "2001:db8" in result
        assert result != "2001:db8::1"  # original IP is altered


class TestLogData:
    def test_creates_log_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_data(tmp, "TestProg", "TestKey", "42", "uuid-123",
                     client_ip="10.0.0.1", user_agent="TestBot/1.0",
                     anonymise=False)
            # Find the log file
            files = os.listdir(tmp)
            assert len(files) == 1
            assert files[0].startswith("p3_runs_")
            assert files[0].endswith(".log")
            with open(os.path.join(tmp, files[0])) as f:
                content = f.read()
            assert "TestProg" in content
            assert "TestKey" in content
            assert "42" in content
            assert "uuid-123" in content
            assert "10.0.0.1" in content
            assert "TestBot/1.0" in content

    def test_anonymise_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_data(tmp, "P", "K", "V", "u",
                     client_ip="192.168.1.50", anonymise=True)
            files = os.listdir(tmp)
            with open(os.path.join(tmp, files[0])) as f:
                content = f.read()
            assert "192.168.1.0" in content
            assert "192.168.1.50" not in content

    def test_no_ip_no_ua(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_data(tmp, "P", "K", "V", "u")
            files = os.listdir(tmp)
            with open(os.path.join(tmp, files[0])) as f:
                content = f.read()
            assert "P\tK\tV\tu" in content
