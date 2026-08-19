from boot_doctor_mcp.beep_codes import lookup_beep_code, normalize_pattern


class TestNormalizePattern:
    def test_plain_short_count(self):
        assert normalize_pattern("10 short") == "10s"

    def test_long_and_short_combo(self):
        assert normalize_pattern("1 long, 2 short") == "1l2s"

    def test_order_is_preserved_not_sorted(self):
        assert normalize_pattern("3 short, 3 long, 3 short") == "3s3l3s"
        assert normalize_pattern("3 long, 3 short") != normalize_pattern("3 short, 3 long")

    def test_abbreviated_letters(self):
        assert normalize_pattern("1L2S") == "1l2s"

    def test_continuous(self):
        assert normalize_pattern("Continuous beeping") == "continuous"

    def test_repeated(self):
        assert normalize_pattern("repeated short beeps") == "repeated_short"


class TestLookupBeepCode:
    def test_real_ami_legacy_hit(self):
        entry = lookup_beep_code("ami_legacy", "9 short")
        assert entry is not None
        assert "CMOS battery" in entry.meaning

    def test_ami_legacy_and_ami_aptio_genuinely_differ_for_same_beep_count(self):
        # The whole reason these are two separate tables, not one merged
        # one: legacy AMIBIOS 8-short and Aptio 8x mean different things.
        legacy = lookup_beep_code("ami_legacy", "8 short")
        aptio = lookup_beep_code("ami_aptio", "8 short")
        assert legacy is not None
        assert aptio is not None
        assert legacy.meaning != aptio.meaning

    def test_award_phoenix_hit(self):
        entry = lookup_beep_code("award_phoenix", "1 long, 2 short")
        assert entry is not None
        assert "graphics card" in entry.meaning.lower()

    def test_unknown_pattern_returns_none_not_a_guess(self):
        assert lookup_beep_code("ami_legacy", "42 short") is None

    def test_unknown_bios_type_returns_none(self):
        assert lookup_beep_code("some_made_up_bios", "1 short") is None

    def test_every_entry_has_a_real_source(self):
        from boot_doctor_mcp.beep_codes import _TABLES

        for table in _TABLES.values():
            for entry in table.values():
                assert entry.source
