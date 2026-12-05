"""python -m kreyoldub [--host 127.0.0.1] [--port 8000] [--env-file .env]"""
from __future__ import annotations

import argparse
import logging
import os


def main() -> None:
    ap = argparse.ArgumentParser(prog="kreyoldub", description="KreyòlDub: dub videos into Haitian Creole.")
    ap.add_argument("--host", default=os.getenv("HOST", "127.0.0.1"),
                    help="Bind address (default 127.0.0.1 = this computer only). Use 0.0.0.0 to expose on your network.")
    ap.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    ap.add_argument("--env-file", default=os.getenv("KREYOLDUB_ENV_FILE", ".env"),
                    help="File with API keys (KEY=VALUE lines). Default: .env")
    args = ap.parse_args()

    from .config import Settings, load_env_file

    load_env_file(args.env_file)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = Settings.from_env()
    log = logging.getLogger("kreyoldub")
    if args.host not in ("127.0.0.1", "localhost", "::1") and not settings.app_password:
        raise SystemExit("Refusing to listen on a network address without KREYOLDUB_PASSWORD set. "
                         "Set a password (see kreyoldub/README.md) or bind to 127.0.0.1.")
    for name, info in settings.public_status()["features"].items():
        log.info("%-14s %s", name, "ready" if info["configured"] else f"NOT CONFIGURED (needs {info.get('needs')})")

    import uvicorn

    from .app import create_app

    uvicorn.run(create_app(settings), host=args.host, port=args.port, log_level="info", proxy_headers=True)


if __name__ == "__main__":
    main()
