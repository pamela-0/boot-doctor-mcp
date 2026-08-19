"""boot-doctor-mcp: a real, deterministic MCP server for PC no-boot/no-
display troubleshooting. No LLM guessing at hardware causes — a plain
rule engine (diagnose.py) plus real, sourced BIOS beep-code tables
(beep_codes.py).

    boot-doctor-mcp                      # stdio, the real entry point clients use
    python -m boot_doctor_mcp.server     # same, for local testing
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from boot_doctor_mcp import beep_codes as beep_codes_module
from boot_doctor_mcp.beep_codes import VALID_BIOS_TYPES
from boot_doctor_mcp.diagnose import diagnose_no_boot

mcp = MCPServer(
    name="boot-doctor-mcp",
    title="Boot Doctor",
    version="0.1.0",
    instructions=(
        "Diagnoses PC no-boot / no-display / no-POST problems using a real, "
        "deterministic rule engine — not an LLM guessing at hardware causes. "
        "`diagnose_symptoms` walks the same power-stage -> CMOS reset -> "
        "minimal-config-test -> swap-test sequence a real technician runs, "
        "ranked by what's cheapest to rule out first. `lookup_beep_code` "
        "checks a beep pattern against real, sourced AMI legacy / AMI Aptio "
        "(UEFI) / Award-Phoenix BIOS beep-code tables — the three are kept "
        "separate on purpose since legacy AMIBIOS and modern AMI Aptio use "
        "genuinely different codes for the same beep counts."
    ),
)


@mcp.tool()
def diagnose_symptoms(
    powers_on: bool,
    fans_spin: bool | None = None,
    fans_stay_running: bool | None = None,
    display_output: bool = False,
    tried_cmos_reset: bool = False,
    tried_minimal_config: bool = False,
    tried_different_cable_or_monitor: bool = False,
) -> str:
    """Real, ranked next troubleshooting steps for a PC that won't boot or
    show any display, given what's already been tried. Not a diagnosis of
    the exact broken part — a real technician's standard sequence, ordered
    by what's cheapest/fastest to rule out first.

    powers_on: does ANYTHING happen when you press the power button (any
      light, any fan movement, any sound) — false means dead/no-power,
      a completely different problem class than a POST failure.
    fans_spin: do the fans spin at all when powered on.
    fans_stay_running: do they keep spinning, or spin briefly then stop
      (the latter is a real, specific PSU/motherboard protection signal).
    display_output: is there ANY video signal reaching the monitor.
    tried_cmos_reset: already removed the CMOS battery / used the
      CLR_CMOS jumper.
    tried_minimal_config: already stripped to CPU + 1 RAM stick + no
      discrete GPU (or GPU alone) to isolate the cause.
    tried_different_cable_or_monitor: already confirmed the monitor and
      cable work on a different, known-good computer.
    """
    steps = diagnose_no_boot(
        powers_on=powers_on,
        fans_spin=fans_spin,
        fans_stay_running=fans_stay_running,
        display_output=display_output,
        tried_cmos_reset=tried_cmos_reset,
        tried_minimal_config=tried_minimal_config,
        tried_different_cable_or_monitor=tried_different_cable_or_monitor,
    )
    if not steps:
        return (
            "Nothing left in this tool's standard sequence — power is present, display works, and "
            "CMOS reset/minimal config/cable checks are all done. If it's still failing, that's a real "
            "signal pointing at a specific component a swap test would isolate faster than more "
            "symptom-based guessing."
        )
    lines = [f"{len(steps)} real next step(s), most useful first:"]
    for step in steps:
        lines.append(f"\n[{step.confidence} confidence] {step.cause}\n-> {step.action}")
    return "\n".join(lines)


@mcp.tool()
def lookup_beep_code(bios_type: str, pattern: str) -> str:
    """Looks up a beep pattern against real, sourced BIOS beep-code
    tables. bios_type must be one of: ami_legacy, ami_aptio, award_phoenix
    — ami_legacy and ami_aptio are genuinely different tables (legacy
    AMIBIOS vs. modern AMI Aptio/UEFI use different codes for the same
    beep counts), pick the wrong one and you'll get the wrong answer, so
    check which BIOS the actual board uses before trusting the result.

    pattern: free text describing what you heard, e.g. "10 short",
      "1 long, 2 short", "continuous", "3 short, 3 long, 3 short".

    Returns None-equivalent text (not a fabricated guess) when the exact
    pattern isn't in the real table this tool has data for — modern
    boards increasingly have no speaker at all and use debug LEDs
    instead, so no match is real information, not a tool failure.
    """
    if bios_type not in VALID_BIOS_TYPES:
        return f"Unknown bios_type {bios_type!r} — must be one of: {', '.join(VALID_BIOS_TYPES)}"

    entry = beep_codes_module.lookup_beep_code(bios_type, pattern)
    if entry is None:
        return (
            f"No match for {pattern!r} in the real {bios_type} table this tool has data for. "
            "This could mean: the pattern was misheard/mistyped, this board customizes its codes "
            "(common with OEMs like HP/Dell), or this board has no speaker and uses debug LEDs "
            "instead — not necessarily that nothing is wrong."
        )
    return f"{entry.pattern_display} ({bios_type}): {entry.meaning}\nSource: {entry.source}"


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
