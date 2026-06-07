"""python -m mcp_advanced [client|server] [--http]"""
import argparse
import asyncio


def main() -> None:
    ap = argparse.ArgumentParser(prog="mcp_advanced")
    ap.add_argument("mode", choices=["client", "server"], default="client", nargs="?")
    ap.add_argument("--http", action="store_true", help="Use StreamableHTTP transport (server mode)")
    ap.add_argument("--config", default="server_config.json", help="Client config file")
    args = ap.parse_args()

    if args.mode == "server":
        from .server import run_server
        transport = "streamable-http" if args.http else "stdio"
        run_server(transport=transport)
    else:
        from .client import run
        asyncio.run(run(args.config))


if __name__ == "__main__":
    main()
