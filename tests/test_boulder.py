"""Tests for boulder.py — Boulder-IO text processing."""

import pytest
from primer3plus_core.boulder import (
    normalize_newlines,
    strip_thermo_path,
    inject_mispriming_libs,
    prepare_input,
    count_primers,
    append_run_metadata,
)


# --- normalize_newlines ---

class TestNormalizeNewlines:
    def test_crlf(self):
        assert normalize_newlines("a\r\nb\r\n") == "a\nb\n"

    def test_bare_cr(self):
        assert normalize_newlines("a\rb\r") == "a\nb\n"

    def test_mixed(self):
        assert normalize_newlines("a\r\nb\rc\n") == "a\nb\nc\n"

    def test_already_lf(self):
        assert normalize_newlines("a\nb\n") == "a\nb\n"

    def test_empty(self):
        assert normalize_newlines("") == ""


# --- strip_thermo_path ---

class TestStripThermoPath:
    def test_strips_tag(self):
        inp = "SEQUENCE_ID=test\nPRIMER_THERMODYNAMIC_PARAMETERS_PATH=/tmp/p\nOTHER=1\n"
        out = strip_thermo_path(inp)
        assert "PRIMER_THERMODYNAMIC_PARAMETERS_PATH" not in out
        assert "SEQUENCE_ID=test" in out
        assert "OTHER=1" in out

    def test_no_tag(self):
        inp = "SEQUENCE_ID=test\nOTHER=1\n"
        assert strip_thermo_path(inp) == inp

    def test_multiple_stripped(self):
        inp = "PRIMER_THERMODYNAMIC_PARAMETERS_PATH=/a\nPRIMER_THERMODYNAMIC_PARAMETERS_PATH=/b\n"
        assert strip_thermo_path(inp) == ""


# --- inject_mispriming_libs ---

class TestInjectMisprimingLibs:
    def test_replaces_primer_lib_prefix(self):
        """The regex replaces the TAG= prefix; the old value stays after it."""
        inp = "PRIMER_MISPRIMING_LIBRARY=old_path\n"
        out = inject_mispriming_libs(inp)
        assert "PRIMER_MISPRIMING_LIBRARY=" in out
        assert "mispriming_lib/" in out
        # The old value is still appended (matches original server behaviour)
        assert out.startswith("PRIMER_MISPRIMING_LIBRARY=")

    def test_replaces_internal_lib_prefix(self):
        inp = "PRIMER_INTERNAL_MISHYB_LIBRARY=old_path\n"
        out = inject_mispriming_libs(inp)
        assert "PRIMER_INTERNAL_MISHYB_LIBRARY=" in out
        assert "mispriming_lib/" in out

    def test_no_lib_tags(self):
        inp = "SEQUENCE_ID=test\n"
        assert inject_mispriming_libs(inp) == inp


# --- prepare_input (integration of the three) ---

class TestPrepareInput:
    def test_full_pipeline(self):
        inp = ("SEQUENCE_ID=test\r\n"
               "PRIMER_THERMODYNAMIC_PARAMETERS_PATH=/tmp\n"
               "PRIMER_MISPRIMING_LIBRARY=old\r\n")
        out = prepare_input(inp)
        assert "\r" not in out
        assert "PRIMER_THERMODYNAMIC_PARAMETERS_PATH" not in out
        assert "mispriming_lib/" in out


# --- count_primers ---

class TestCountPrimers:
    def test_zero(self):
        assert count_primers("SEQUENCE_ID=test\n") == 0

    def test_counts_all_types(self):
        out = ("PRIMER_LEFT_NUM_RETURNED=3\n"
               "PRIMER_INTERNAL_NUM_RETURNED=1\n"
               "PRIMER_RIGHT_NUM_RETURNED=2\n")
        assert count_primers(out) == 6

    def test_partial(self):
        out = "PRIMER_LEFT_NUM_RETURNED=5\n"
        assert count_primers(out) == 5


# --- append_run_metadata ---

class TestAppendRunMetadata:
    def test_uuid_only(self):
        out = append_run_metadata("DATA=1\n", "abc-123")
        assert "P3P_UUID=abc-123" in out
        assert "P3P_ERROR" not in out

    def test_uuid_and_error(self):
        out = append_run_metadata("DATA=1\n", "abc-123", error="boom")
        assert "P3P_UUID=abc-123" in out
        assert "P3P_ERROR=boom" in out
