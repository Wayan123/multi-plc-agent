"""Command line entry: run the router over stdio, or check the backends once."""
from __future__ import annotations

import argparse
import io
import json
import sys

from . import __version__
from .config import ConfigError, load_config
from .router import Router, StdioServer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="multi-plc-agent", description=__doc__)
    parser.add_argument("--config", required=True, help="backends JSON file (see config.example.json)")
    parser.add_argument("--check", action="store_true",
                        help="start every backend, print status as JSON and exit")
    parser.add_argument("--client", metavar="NAME",
                        help="AI client registration: vscode, copilot-cli, codex, cursor, devin, zcode, claude-desktop, "
                             "claude-code, antigravity, gemini-cli; 'all' = every installed client; "
                             "'list' = clients and files; 'status' = where multi-plc is registered")
    parser.add_argument("--client-write", action="store_true",
                        help="with --client: merge the entry into the client's config file (keeps a .bak)")
    parser.add_argument("--scope", choices=["user", "project"], default="user",
                        help="with --client: the user's own config (default) or a project folder's config")
    parser.add_argument("--project", help="with --scope project: project folder (default: current folder)")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        specs = load_config(args.config)
    except ConfigError as error:
        print(f"multi-plc-agent: {error}", file=sys.stderr)
        return 2
    if args.client:
        from .clients import run as client_run
        try:
            return client_run(args.config, args.client, args.client_write, args.project, scope=args.scope)
        except ValueError as error:
            print(f"multi-plc-agent: {error}", file=sys.stderr)
            return 2
    router = Router(specs)
    if args.check:
        try:
            router.start({"name": "multi-plc-agent-check", "version": __version__})
            status = router.backend_status()
        finally:
            router.stop()
        print(json.dumps(status, ensure_ascii=False, indent=2))
        rows = status["backends"]
        return 0 if rows and all(row["status"] == "running" for row in rows) else 1
    stdin = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8")
    stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    StdioServer(router, stdin, stdout).serve()
    return 0


if __name__ == "__main__":
    sys.exit(main())
