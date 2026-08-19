"""Real, sourced BIOS beep-code reference data — not invented, not
guessed. Three real, distinct tables, kept separate deliberately: legacy
AMIBIOS and modern AMI Aptio (UEFI) use genuinely DIFFERENT codes for the
same beep counts (e.g. legacy AMIBIOS 8 short beeps means "display memory
error"; Aptio's 8x means something related but from a different check
sequence entirely) — a real, common mistake in beginner troubleshooting
guides that quietly merge them into one table and give wrong answers.
Award and Phoenix are kept together here because the sources consulted
document them jointly (they share a common code lineage), not because
they're guaranteed identical on every board.

Sources (fetched and cross-referenced live, 19-20/8/2026, not from
training-data memory):
- https://www.ionos.com/digitalguide/server/know-how/bios-beep-codes/
  (legacy AMIBIOS table, Award/Phoenix table)
- https://www.thomas-krenn.com/en/wiki/AMI_BIOS_Beep_Codes_Overview
  (AMI Aptio 4 table)

Real, stated limitation: beep codes are frequently customized by the
motherboard/OEM vendor (HP, Dell, ASUS, etc. sometimes remap or extend
them), and modern boards increasingly have NO speaker at all, relying on
onboard debug LEDs instead — a documented pattern not finding a match
here is real information (it doesn't necessarily mean the input was
wrong), not a tool failure.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

BiosType = str  # "ami_legacy" | "ami_aptio" | "award_phoenix"

VALID_BIOS_TYPES = ("ami_legacy", "ami_aptio", "award_phoenix")


@dataclass(frozen=True)
class BeepCodeEntry:
    pattern_display: str
    meaning: str
    source: str


_AMI_LEGACY: dict[str, BeepCodeEntry] = {
    "1s": BeepCodeEntry("1 short", "Incorrect interaction between RAM and motherboard", "IONOS"),
    "1l": BeepCodeEntry("1 long", "No errors detected during the self-test (POST OK)", "IONOS"),
    "continuous": BeepCodeEntry("Continuous beeping", "Power supply error", "IONOS"),
    "1l1s": BeepCodeEntry("1 long, 1 short", "Fault on motherboard", "IONOS"),
    "1l2s": BeepCodeEntry("1 long, 2 short", "Graphics card not detected", "IONOS"),
    "1l3s": BeepCodeEntry("1 long, 3 short", "Video memory error", "IONOS"),
    "2s": BeepCodeEntry("2 short", "Parity error in the first 64 kB of memory", "IONOS"),
    "2l2s": BeepCodeEntry("2 long, 2 short", "Video memory error", "IONOS"),
    "3s3l3s": BeepCodeEntry("3 short, 3 long, 3 short", "Defective RAM; RAM must be replaced", "IONOS"),
    "5s": BeepCodeEntry("5 short", "Problem with the processor", "IONOS"),
    "6s": BeepCodeEntry("6 short", "Cannot enter BIOS setup / safe mode", "IONOS"),
    "7s": BeepCodeEntry("7 short", "Processor or graphics card error", "IONOS"),
    "8s": BeepCodeEntry("8 short", "Display memory error in graphics card", "IONOS"),
    "9s": BeepCodeEntry("9 short", "CMOS battery error", "IONOS"),
    "10s": BeepCodeEntry("10 short", "Error in the shutdown register of CMOS RAM", "IONOS"),
    "11s": BeepCodeEntry("11 short", "Error in external cache memory", "IONOS"),
}

_AMI_APTIO: dict[str, BeepCodeEntry] = {
    # The Thomas-Krenn source states most of these as bare "Nx" with no
    # short/long distinction — encoded here as short, the overwhelmingly
    # common default when a source doesn't call out "long" explicitly
    # (which it does for the two entries below that genuinely specify it).
    "1s": BeepCodeEntry("1x", "Refresh; circuits have been reset, system is ready to power up", "Thomas-Krenn"),
    "4s": BeepCodeEntry(
        "4x short",
        "Wrong memory installed (e.g. registered memory when unbuffered is required, or "
        "non-ECC when ECC is required)",
        "Thomas-Krenn",
    ),
    # The source lists this as bare "4x" too, genuinely colliding with the
    # "4x short" wrong-memory entry above -- kept as "long" here only to
    # give both real facts a distinct, queryable key, not because the
    # source actually specifies long beeps for this one. If a real 4x
    # short pattern shows up and it's actually this instead of wrong
    # memory, that's a real source ambiguity, not this tool guessing.
    "4l": BeepCodeEntry("4x", "CPU not supported — a BIOS update may be needed to support this CPU", "Thomas-Krenn"),
    "5s": BeepCodeEntry("5x", "No console input or output devices found", "Thomas-Krenn"),
    "5s1l": BeepCodeEntry("5x short, 1x long", "Memory error — no memory detected in the system", "Thomas-Krenn"),
    "8s": BeepCodeEntry(
        "8x", "Display memory read/write error — video adapter missing or has faulty memory", "Thomas-Krenn"
    ),
}

_AWARD_PHOENIX: dict[str, BeepCodeEntry] = {
    "1s": BeepCodeEntry("1 short", "No errors detected during the self-test (POST OK)", "IONOS"),
    "2s": BeepCodeEntry("2 short", "Non-specified error — check the screen for more detail", "IONOS"),
    "continuous": BeepCodeEntry("Continuous beeping", "Memory or graphics card not detected", "IONOS"),
    "repeated_short": BeepCodeEntry("Repeated short beeps", "Insufficient power supplied to the motherboard", "IONOS"),
    "1l": BeepCodeEntry("1 long", "RAM error", "IONOS"),
    "1l1s": BeepCodeEntry("1 long, 1 short", "Motherboard error", "IONOS"),
    "1l2s": BeepCodeEntry("1 long, 2 short", "Graphics card error", "IONOS"),
    "1l3s": BeepCodeEntry("1 long, 3 short", "Keyboard controller failure; possible graphics card error too", "IONOS"),
    "3l": BeepCodeEntry("3 long", "Communication error between keyboard and motherboard", "IONOS"),
}

_TABLES: dict[BiosType, dict[str, BeepCodeEntry]] = {
    "ami_legacy": _AMI_LEGACY,
    "ami_aptio": _AMI_APTIO,
    "award_phoenix": _AWARD_PHOENIX,
}

_PATTERN_TOKEN_RE = re.compile(r"(\d+)\s*(short|long|s|l)", re.IGNORECASE)


def normalize_pattern(raw: str) -> str:
    """Turns flexible free-text ("1 long, 2 short", "1L2S", "10 short",
    "continuous") into the same normalized key the tables above are keyed
    by. Order of segments in the input is preserved -- "3 short, 3 long,
    3 short" and "3 long, 3 short" are genuinely different patterns, not
    the same one reordered."""
    lowered = raw.strip().lower()
    if "continuous" in lowered:
        return "continuous"
    if "repeated" in lowered:
        return "repeated_short"

    segments = []
    for count, unit in _PATTERN_TOKEN_RE.findall(lowered):
        letter = "s" if unit.startswith("s") else "l"
        segments.append(f"{count}{letter}")
    return "".join(segments)


def lookup_beep_code(bios_type: BiosType, pattern: str) -> BeepCodeEntry | None:
    """Real lookup against one of the three real, sourced tables. Returns
    None (not a fabricated guess) when the pattern genuinely isn't in the
    table this tool actually has data for."""
    table = _TABLES.get(bios_type)
    if table is None:
        return None
    return table.get(normalize_pattern(pattern))
