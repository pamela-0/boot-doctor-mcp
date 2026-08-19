"""Real, deterministic no-boot/no-POST diagnostic decision tree —
NOT an LLM guessing at hardware failures. Nobody wants a language model
hallucinating "your GPU is dead" when it isn't; this is a plain rule
engine encoding the same real, standard troubleshooting sequence
documented across GamersNexus, Micro Center, and Intel's own guides:
power stage -> CMOS reset -> minimal config test -> swap test. Same
methodology used live, 19-20/8/2026, walking through a real HP Z240
no-display case.

Every returned step states its own confidence honestly — this tool
narrows the search space and orders what to try first by cost/likelihood,
it does not claim to diagnose the exact failure. A real repair often
still needs a swap test against known-good parts, which this tool says
explicitly rather than pretending symptom-matching alone can replace it.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DiagnosisStep:
    priority: int  # lower = try first (cheaper/faster/more likely)
    cause: str
    action: str
    confidence: str  # "high" | "medium" | "low"


def diagnose_no_boot(
    powers_on: bool,
    fans_spin: bool | None = None,
    fans_stay_running: bool | None = None,
    display_output: bool = False,
    tried_cmos_reset: bool = False,
    tried_minimal_config: bool = False,
    tried_different_cable_or_monitor: bool = False,
) -> list[DiagnosisStep]:
    """Returns real, ranked next steps for a system that isn't
    booting/displaying anything, given what's already been tried.
    Nothing here is invented per-case — it's the same fixed sequence a
    real technician runs, ordered by what's cheapest to rule out first."""
    if not powers_on:
        return [
            DiagnosisStep(
                priority=0,
                cause="No power reaching the system at all — this is before BIOS/POST even starts",
                action="Check the wall outlet itself, the power cable, the PSU's own on/off rocker switch "
                "on the back, and that the 24-pin/CPU power connectors are actually seated. Try a "
                "different known-good outlet/cable before assuming anything internal is at fault.",
                confidence="high",
            )
        ]

    steps: list[DiagnosisStep] = []

    if fans_spin is True and fans_stay_running is False:
        steps.append(
            DiagnosisStep(
                priority=0,
                cause="Fans spin briefly then stop — a classic sign of the PSU or motherboard tripping "
                "its own short-circuit/overcurrent protection almost immediately",
                action="Swap test the PSU: try this PSU in another machine, or a different known-good PSU "
                "in this one. This points at PSU/board, not RAM or GPU.",
                confidence="high",
            )
        )

    if not display_output and not tried_different_cable_or_monitor:
        steps.append(
            DiagnosisStep(
                priority=1,
                cause="Haven't ruled out the monitor or cable itself yet",
                action="Test this exact monitor and cable on a different, known-working computer — "
                "cheapest possible check, rules out the one variable that isn't the PC at all.",
                confidence="medium",
            )
        )

    if not tried_cmos_reset:
        steps.append(
            DiagnosisStep(
                priority=1,
                cause="BIOS/CMOS may be holding an invalid configuration, especially after any recent "
                "hardware change (RAM, GPU, etc.)",
                action="Reset CMOS: power off and unplug, remove the coin-cell battery for about a "
                "minute (or short the CLR_CMOS jumper if the board has one), then reconnect.",
                confidence="medium",
            )
        )

    if tried_cmos_reset and not tried_minimal_config:
        steps.append(
            DiagnosisStep(
                priority=2,
                cause="Can't yet tell whether the cause is RAM, GPU, or the board/CPU itself",
                action="Strip to a minimal config: CPU + exactly 1 known-good RAM stick in the slot "
                "closest to the CPU (channel A, slot 1) + no discrete GPU if the board has its own "
                "video output. Add parts back one at a time from there.",
                confidence="medium",
            )
        )

    if tried_cmos_reset and tried_minimal_config and not display_output:
        steps.append(
            DiagnosisStep(
                priority=3,
                cause="Config-level troubleshooting is exhausted with no result — real signal pointing "
                "at the motherboard, CPU, or PSU rather than RAM/GPU/BIOS settings",
                action="Swap test: try this PSU, RAM, or GPU in a different known-good machine, or "
                "known-good parts in this one. A local repair shop can usually do this in minutes if "
                "you don't have spare parts.",
                confidence="high",
            )
        )

    return sorted(steps, key=lambda s: s.priority)
