"""MCP door over the match server. Optional: `uv sync --extra mcp`.

Run over stdio (for a local wye child or Claude Code) or streamable HTTP:
    sn5-mcp                       # stdio
    sn5-mcp --http --port 8765    # HTTP, for a connector behind a door you choose
"""

import argparse

from .server import MatchServer


def build(root=None):
    from mcp.server.fastmcp import FastMCP

    srv = MatchServer(root)
    mcp = FastMCP("same-nickel")

    @mcp.tool()
    def match_new(seed: int | None = None, mode: str = "race", rules_seat: bool = False) -> dict:
        """Start a match. mode: race (bank 300 t refined Ni) or sandbox. rules_seat=True lets rules play."""
        return srv.match_new(seed, mode, {"P": "rules" if rules_seat else "mind"})

    @mcp.tool()
    def match_list() -> list[str]:
        """Matches on this server."""
        return srv.match_list()

    @mcp.tool()
    def report(match_id: str, seat: str = "P") -> str:
        """Your fogged CHOFF report for this rouse, ending with the reply shape."""
        return srv.report(match_id, seat)

    @mcp.tool()
    def orders(match_id: str, text: str, seat: str = "P") -> dict:
        """Send your CHOFF reply. Refused lines come back with the fix; nothing is recorded then."""
        return srv.orders(match_id, seat, text)

    @mcp.tool()
    def status(match_id: str, seat: str = "P") -> dict:
        """Rouse, hour, who the match is waiting on, and your side's numbers."""
        return srv.status(match_id, seat)

    @mcp.tool()
    def events(match_id: str, since_h: float = 0.0, limit: int = 200) -> list[dict]:
        """The world's evidence (burns, discs, slag, assemblies) since an hour."""
        return srv.events(match_id, since_h, limit)

    return mcp


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sn5-mcp")
    ap.add_argument("--root", default=None, help="where match tapes live")
    ap.add_argument("--http", action="store_true")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args(argv)
    mcp = build(a.root)
    if a.http:
        mcp.settings.host, mcp.settings.port = a.host, a.port
        mcp.run(transport="streamable-http")
    else:
        mcp.run()


if __name__ == "__main__":
    main()
