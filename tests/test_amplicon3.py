"""Tests for amplicon3 input parsing in boulder.py."""

import pytest
from primer3plus_core.boulder import parse_amplicon3_input


VALID_INPUT = (
    "SEQUENCE_TEMPLATE=" + "ACGTACGT" * 10 + "\n"  # 80 bp
    "PRIMER_SALT_MONOVALENT=50.0\n"
    "PRIMER_SALT_DIVALENT=1.5\n"
    "PRIMER_DNTP_CONC=0.6\n"
    "PRIMER_DMSO_CONC=0.0\n"
    "PRIMER_DMSO_FACTOR=0.6\n"
    "PRIMER_FORMAMIDE_CONC=0.0\n"
    "PRIMER_TM_FORMULA=1\n"
    "PRIMER_SALT_CORRECTIONS=1\n"
    "PRIMER_AMPLICON_FORMULA=1\n"
)


class TestParseAmplicon3Input:
    def test_valid(self):
        dat = parse_amplicon3_input(VALID_INPUT)
        assert len(dat["seq"]) == 80
        assert dat["mv"] == "50.0"
        assert dat["tp"] == "1"
        # default temp is float -10.0 (no SEQUENCE_MELTINGTEMP in input)
        assert float(dat["temp"]) == -10.0

    def test_seq_too_short(self):
        inp = "SEQUENCE_TEMPLATE=ACGTACGT\n"  # 8 bp
        with pytest.raises(ValueError, match="short"):
            parse_amplicon3_input(inp)

    def test_monovalent_range(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_MONOVALENT=50.0",
                                  "PRIMER_SALT_MONOVALENT=0.5")
        with pytest.raises(ValueError, match="Monovalent"):
            parse_amplicon3_input(inp)

    def test_divalent_range(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_DIVALENT=1.5",
                                  "PRIMER_SALT_DIVALENT=2000.0")
        with pytest.raises(ValueError, match="Divalent"):
            parse_amplicon3_input(inp)

    def test_dntp_range_high(self):
        inp = VALID_INPUT.replace("PRIMER_DNTP_CONC=0.6",
                                  "PRIMER_DNTP_CONC=5000.0")
        with pytest.raises(ValueError, match="DNTPs"):
            parse_amplicon3_input(inp)

    def test_dmso_range_high(self):
        inp = VALID_INPUT.replace("PRIMER_DMSO_CONC=0.0",
                                  "PRIMER_DMSO_CONC=200.0")
        with pytest.raises(ValueError, match="DMSO conc"):
            parse_amplicon3_input(inp)

    def test_dmso_factor_range(self):
        inp = VALID_INPUT.replace("PRIMER_DMSO_FACTOR=0.6",
                                  "PRIMER_DMSO_FACTOR=20.0")
        with pytest.raises(ValueError, match="DMSO factor"):
            parse_amplicon3_input(inp)

    def test_formamide_range(self):
        inp = VALID_INPUT.replace("PRIMER_FORMAMIDE_CONC=0.0",
                                  "PRIMER_FORMAMIDE_CONC=5000.0")
        with pytest.raises(ValueError, match="Formamide"):
            parse_amplicon3_input(inp)

    def test_tp_range(self):
        inp = VALID_INPUT.replace("PRIMER_TM_FORMULA=1",
                                  "PRIMER_TM_FORMULA=5")
        with pytest.raises(ValueError, match="thermodyn"):
            parse_amplicon3_input(inp)

    def test_sal_range(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_CORRECTIONS=1",
                                  "PRIMER_SALT_CORRECTIONS=5")
        with pytest.raises(ValueError, match="Salt correction"):
            parse_amplicon3_input(inp)

    def test_mf_range(self):
        inp = VALID_INPUT.replace("PRIMER_AMPLICON_FORMULA=1",
                                  "PRIMER_AMPLICON_FORMULA=5")
        with pytest.raises(ValueError, match="Tm calculation"):
            parse_amplicon3_input(inp)

    def test_melting_temp_range(self):
        inp = VALID_INPUT + "SEQUENCE_MELTINGTEMP=150.0\n"
        with pytest.raises(ValueError, match="melting"):
            parse_amplicon3_input(inp)

    def test_melting_temp_valid(self):
        inp = VALID_INPUT + "SEQUENCE_MELTINGTEMP=72.0\n"
        dat = parse_amplicon3_input(inp)
        assert dat["temp"] == "72.0"

    def test_strips_non_numeric(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_MONOVALENT=50.0",
                                  "PRIMER_SALT_MONOVALENT=50.0 mM")
        dat = parse_amplicon3_input(inp)
        assert dat["mv"] == "50.0"

    # --- Negative input rejection ---

    def test_negative_mvalent_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_MONOVALENT=50.0",
                                  "PRIMER_SALT_MONOVALENT=-50.0")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_amplicon3_input(inp)

    def test_negative_dvalent_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_SALT_DIVALENT=1.5",
                                  "PRIMER_SALT_DIVALENT=-1.5")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_amplicon3_input(inp)

    def test_negative_dntp_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_DNTP_CONC=0.6",
                                  "PRIMER_DNTP_CONC=-0.6")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_amplicon3_input(inp)

    def test_negative_dmso_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_DMSO_CONC=0.0",
                                  "PRIMER_DMSO_CONC=-5.0")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_amplicon3_input(inp)

    def test_negative_dmso_factor_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_DMSO_FACTOR=0.6",
                                  "PRIMER_DMSO_FACTOR=-0.6")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_amplicon3_input(inp)

    def test_negative_formamide_rejected(self):
        inp = VALID_INPUT.replace("PRIMER_FORMAMIDE_CONC=0.0",
                                  "PRIMER_FORMAMIDE_CONC=-10.0")
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_amplicon3_input(inp)

    def test_negative_melting_temp_rejected(self):
        inp = VALID_INPUT + "SEQUENCE_MELTINGTEMP=-72.0\n"
        with pytest.raises(ValueError, match="negative|Negative"):
            parse_amplicon3_input(inp)
