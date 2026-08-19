from boot_doctor_mcp.diagnose import diagnose_no_boot


class TestDiagnoseNoBoot:
    def test_no_power_returns_only_the_power_stage_check(self):
        steps = diagnose_no_boot(powers_on=False)

        assert len(steps) == 1
        assert "power" in steps[0].cause.lower()
        assert steps[0].confidence == "high"

    def test_fans_spin_then_stop_flags_psu_or_board_high_confidence(self):
        steps = diagnose_no_boot(powers_on=True, fans_spin=True, fans_stay_running=False)

        matches = [s for s in steps if "trip" in s.cause.lower() or "protection" in s.cause.lower()]
        assert matches
        assert matches[0].confidence == "high"

    def test_recommends_cmos_reset_first_when_not_yet_tried(self):
        steps = diagnose_no_boot(powers_on=True, display_output=False)

        assert any("cmos" in s.cause.lower() for s in steps)

    def test_does_not_recommend_cmos_reset_again_once_already_tried(self):
        steps = diagnose_no_boot(powers_on=True, display_output=False, tried_cmos_reset=True)

        assert not any("cmos" in s.cause.lower() for s in steps)

    def test_recommends_minimal_config_only_after_cmos_reset_tried(self):
        before = diagnose_no_boot(powers_on=True, display_output=False, tried_cmos_reset=False)
        after = diagnose_no_boot(powers_on=True, display_output=False, tried_cmos_reset=True)

        assert not any("minimal config" in s.cause.lower() or "minimal" in s.action.lower() for s in before)
        assert any("minimal" in s.action.lower() for s in after)

    def test_recommends_swap_test_only_after_cmos_and_minimal_config_both_tried(self):
        steps = diagnose_no_boot(
            powers_on=True,
            display_output=False,
            tried_cmos_reset=True,
            tried_minimal_config=True,
        )

        assert any("swap test" in s.action.lower() for s in steps)

    def test_recommends_checking_cable_when_no_display_and_not_yet_checked(self):
        steps = diagnose_no_boot(powers_on=True, display_output=False, tried_different_cable_or_monitor=False)

        assert any("monitor" in s.cause.lower() or "cable" in s.cause.lower() for s in steps)

    def test_does_not_recommend_cable_check_once_already_done(self):
        steps = diagnose_no_boot(powers_on=True, display_output=False, tried_different_cable_or_monitor=True)

        assert not any("haven't ruled out the monitor" in s.cause.lower() for s in steps)

    def test_everything_tried_and_working_returns_no_steps(self):
        steps = diagnose_no_boot(
            powers_on=True,
            display_output=True,
            tried_cmos_reset=True,
            tried_minimal_config=True,
            tried_different_cable_or_monitor=True,
        )

        assert steps == []

    def test_steps_are_sorted_by_priority_ascending(self):
        steps = diagnose_no_boot(powers_on=True, fans_spin=True, fans_stay_running=False, display_output=False)

        priorities = [s.priority for s in steps]
        assert priorities == sorted(priorities)
