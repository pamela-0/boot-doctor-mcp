"""Copies this package's bundled SKILL.md into the caller's project so
Claude Code picks it up automatically — ships inside the same PyPI
package as the server itself, not fetched separately from GitHub.

`claude mcp add` has no post-install hook to trigger this on its own, so
the honest install flow is two commands from the same package, not one:

    pip install boot-doctor-mcp
    claude mcp add boot-doctor-mcp -- boot-doctor-mcp
    boot-doctor-mcp-install-skill
"""

from __future__ import annotations

from importlib import resources
from pathlib import Path


def main() -> None:
    target_dir = Path.cwd() / ".claude" / "skills" / "boot-doctor-mcp"
    target_dir.mkdir(parents=True, exist_ok=True)
    target_file = target_dir / "SKILL.md"

    source = resources.files("boot_doctor_mcp.skill").joinpath("SKILL.md")
    target_file.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

    print(f"Installed skill to {target_file}")


if __name__ == "__main__":
    main()
