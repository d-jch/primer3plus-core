"""Tests for prefold (UNAFold) input parsing in boulder.py."""

import pytest
from primer3plus_core.boulder import parse_prefold_input


VALID_INPUT = (
    "PRIMER_ANNEALING_TEMP=52.0\n"
    "PRIMER_SALT_DIVALENT=1.5\n"
    "PRIMER_SALT_MONOVALENT=50.0\n"
    "PRIMER_FIRST_BASE_INDEX=1\n"
    "SEQUENCE_ID=mygene\n"
    "SEQUENCE_INCLUDED_REGION=1,100\n"
    "SEQUENCE_TEMPLATE=" + "ACGTACGT" * 15 + "\n"  # 120 bp
)


class TestParsePrefoldInput:
    def test_valid(self):
        dat = parse_prefold_input(VALID_INPUT)
        assert dat["temp"] == "52.0"
        assert dat["mv"] == "50.0"
        assert dat["dv"] == "1.5"
        assert dat["start"] == 1
        assert dat["seq_id"] == "mygene"
        assert len(dat["seq"]) == 120
        assert dat["incl_found"] is True
        assert dat["incl_start"] == 1
        assert dat["incl_len"] == 100

    def test_seq_too_short(self):
        inp = VALID_INPUT.replace("ACGTACGT" * 15, "ACGTACGT")  # 8 bp
        with pytest.raises(ValueError, match="short"):
            parse_prefold_input(inp)

    def test_seq_too_long(self):
        # use_seq derives from SEQUENCE_INCLUDED_REGION; build input where
        # included region is long enough to exceed the 2000 bp limit.
        long_seq = "ACGT" * 600  # 2400 bp
        inp = (
            "PRIMER_ANNEALING_TEMP=52.0\n"
            "PRIMER_SALT_DIVALENT=1.5\n"
            "PRIMER_SALT_MONOVALENT=50.0\n"
            "PRIMER_FIRST_BASE_INDEX=1\n"
            "SEQUENCE_ID=test\n"
            "SEQUENCE_INCLUDED_REGION=1,2200\n"
            "SEQUENCE_TEMPLATE=" + long_seq + "\n"
        )
        with pytest.raises(ValueError, match="long"):
            parse_prefold_input(inp)

    def test_monovalent_out_of_range(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_MONOVALENT=50.0",
                                  "PRIMER_SALT_MONOVALENT=0.5")
        with pytest.raises(ValueError, match="Monovalent"):
            parse_prefold_input(inp)

    def test_divalent_out_of_range_high(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_DIVALENT=1.5",
                                  "PRIMER_SALT_DIVALENT=5000.0")
        with pytest.raises(ValueError, match="Divalent"):
            parse_prefold_input(inp)

    def test_temp_out_of_range(self):
        inp = VALID_INPUT.replace("PRIMER_ANNEALING_TEMP=52.0",
                                  "PRIMER_ANNEALING_TEMP=0.5")
        with pytest.raises(ValueError, match="Annealing"):
            parse_prefold_input(inp)

    def test_strips_non_numeric_chars(self):
        inp = VALID_INPUT.replace("PRIMER_ANNEALING_TEMP=52.0",
                                  "PRIMER_ANNEALING_TEMP=52.0°C")
        dat = parse_prefold_input(inp)
        assert dat["temp"] == "52.0"

    def test_data_field_accumulates_known_tags(self):
        dat = parse_prefold_input(VALID_INPUT)
        assert "PRIMER_ANNEALING_TEMP=52.0" in dat["data"]
        assert "SEQUENCE_TEMPLATE=" in dat["data"]

    # --- Negative input rejection ---

    def test_negative_temp_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_ANNEALING_TEMP=52.0",
                                  "PRIMER_ANNEALING_TEMP=-52.0")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_prefold_input(inp)

    def test_negative_mvalent_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_MONOVALENT=50.0",
                                  "PRIMER_SALT_MONOVALENT=-50.0")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_prefold_input(inp)

    def test_negative_dvalent_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_DIVALENT=1.5",
                                  "PRIMER_SALT_DIVALENT=-1.5")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_prefold_input(inp)
