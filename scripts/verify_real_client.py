"""Real-client verification: launches boot-doctor-mcp as a real subprocess
over stdio and talks to it with the real mcp.client.ClientSession -- the
exact path a real MCP client uses. Smoke test after any change:

    python scripts/verify_real_client.py
"""

import asyncio
import sys

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "boot_doctor_mcp.server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            print(f"Real handshake OK -- server: {init.server_info.name} v{init.server_info.version}")

            tools = await session.list_tools()
            print(f"Real tools advertised: {[t.name for t in tools.tools]}")

            result = await session.call_tool(
                "diagnose_symptoms",
                {"powers_on": True, "fans_spin": True, "fans_stay_running": False, "display_output": False},
            )
            print("\nReal diagnose_symptoms call result:")
            print(result.content[0].text)

            result = await session.call_tool(
                "lookup_beep_code", {"bios_type": "ami_legacy", "pattern": "9 short"}
            )
            print("\nReal lookup_beep_code call result:")
            print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
