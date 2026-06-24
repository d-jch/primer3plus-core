"""Tests for settings.py — settings file access."""

import os
import pytest
from primer3plus_core.settings import get_settings_path, load_default_settings
from primer3plus_core.config import SETTINGS_FILES_DIR


class TestGetSettingsPath:
    def test_existing_file(self):
        path = get_settings_path("default_settings.json")
        assert path is not None
        assert os.path.isfile(path)
        assert path.endswith("default_settings.json")

    def test_nonexistent_file(self):
        assert get_settings_path("does_not_exist.json") is None

    def test_directory_traversal_blocked(self):
        assert get_settings_path("../../etc/passwd") is None

    def test_empty_name(self):
        assert get_settings_path("") is None


class TestLoadDefaultSettings:
    def test_returns_json_string(self):
        text = load_default_settings()
        import json
        data = json.loads(text)
        assert "def" in data

    def test_contains_expected_keys(self):
        text = load_default_settings()
        assert "P3P_GB_DB" in text  # still in defaults (legacy)
        assert "PRIMER_NUM_RETURN" in text
