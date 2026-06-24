"""Tests for files.py — UUID validation, file helpers."""

import os
import tempfile
import pytest
from primer3plus_core.files import (
    is_valid_uuid,
    allowed_file,
    new_uuid,
    work_dir,
    ensure_log_dir,
    input_path,
    output_path,
    upload_path,
)


class TestIsValidUuid:
    def test_valid(self):
        assert is_valid_uuid("550e8400-e29b-41d4-a716-446655440000")

    def test_valid_with_suffix(self):
        assert is_valid_uuid("550e8400-e29b-41d4-a716-446655440000-a")
        assert is_valid_uuid("550e8400-e29b-41d4-a716-446655440000-pc")

    def test_invalid(self):
        assert not is_valid_uuid("not-a-uuid")
        assert not is_valid_uuid("")
        assert not is_valid_uuid("550e8400-e29b-41d4-a716")  # too short

    def test_uppercase_rejected(self):
        assert not is_valid_uuid("550E8400-E29B-41D4-A716-446655440000")


class TestAllowedFile:
    def test_json(self):
        assert allowed_file("settings.json")

    def test_fa(self):
        assert allowed_file("seq.fa")

    def test_bed(self):
        assert allowed_file("primers.bed")

    def test_exe_rejected(self):
        assert not allowed_file("evil.exe")

    def test_no_extension_rejected(self):
        assert not allowed_file("noext")


class TestWorkDir:
    def test_creates_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            sf = work_dir(tmp, "550e8400-e29b-41d4-a716-446655440000")
            assert os.path.isdir(sf)
            assert sf.endswith("55")  # first two hex chars

    def test_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            uuidstr = "550e8400-e29b-41d4-a716-446655440000"
            sf1 = work_dir(tmp, uuidstr)
            sf2 = work_dir(tmp, uuidstr)
            assert sf1 == sf2


class TestEnsureLogDir:
    def test_creates(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = os.path.join(tmp, "logs")
            ensure_log_dir(log_dir)
            assert os.path.isdir(log_dir)


class TestPathBuilders:
    def test_input_path(self):
        assert input_path("/sf", "abc") == "/sf/p3p_abc_input.txt"

    def test_input_path_custom_prefix(self):
        assert input_path("/sf", "abc", prefix="prf") == "/sf/prf_abc_input.txt"

    def test_output_path(self):
        assert output_path("/sf", "abc") == "/sf/p3p_abc_output.txt"

    def test_upload_path(self):
        assert upload_path("/sf", "abc") == "/sf/p3p_abc_upload.txt"
