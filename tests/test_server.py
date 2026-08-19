"""Real MCP-protocol-level tests: calls go through `mcp.call_tool()` --
the actual dispatch path a real MCP client uses."""

import pytest

from boot_doctor_mcp.server import mcp


def _text(result) -> str:
    return result.content[0].text


class TestDiagnoseSymptomsTool:
    @pytest.mark.asyncio
    async def test_no_power_case_through_the_real_tool_call(self):
        result = await mcp.call_tool("diagnose_symptoms", {"powers_on": False})

        assert "power" in _text(result).lower()

    @pytest.mark.asyncio
    async def test_everything_already_tried_reports_nothing_left(self):
        result = await mcp.call_tool(
            "diagnose_symptoms",
            {
                "powers_on": True,
                "display_output": True,
                "tried_cmos_reset": True,
                "tried_minimal_config": True,
                "tried_different_cable_or_monitor": True,
            },
        )

        assert "swap test" in _text(result).lower()


class TestLookupBeepCodeTool:
    @pytest.mark.asyncio
    async def test_real_hit_through_the_real_tool_call(self):
        result = await mcp.call_tool("lookup_beep_code", {"bios_type": "ami_legacy", "pattern": "9 short"})

        assert "CMOS battery" in _text(result)

    @pytest.mark.asyncio
    async def test_unknown_bios_type_is_reported_not_a_crash(self):
        result = await mcp.call_tool("lookup_beep_code", {"bios_type": "totally_made_up", "pattern": "1 short"})

        assert "Unknown bios_type" in _text(result)

    @pytest.mark.asyncio
    async def test_real_tools_are_advertised(self):
        tools = await mcp.list_tools()
        names = [t.name for t in tools]

        assert "diagnose_symptoms" in names
        assert "lookup_beep_code" in names
