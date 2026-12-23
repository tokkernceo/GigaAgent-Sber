"""Точка входа: команда gigachat и python -m gigachat_cli."""

import os
import sys
from pathlib import Path
from typing import List, Optional
# import asyncio



# if sys.platform.startswith("win"):
#     asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Автоподстановка сертификата Минцифры из папки certs/ рядом с пакетом.
# Путь вычисляется относительно файла, поэтому не зависит от машины и cwd.
_cert = Path(__file__).resolve().parent.parent / "certs" / "russian_trusted_root_ca.crt"
if _cert.is_file() and "GIGACHAT_CA_BUNDLE_FILE" not in os.environ:
    os.environ["GIGACHAT_CA_BUNDLE_FILE"] = str(_cert)


def main(argv: Optional[List[str]] = None) -> int:
    argv = sys.argv[1:] if argv is None else argv

    if argv and argv != ["--yolo"]:
        from gigachat_cli.cli import main as cli_main
        return cli_main(argv)

    from gigachat_cli.main import Main
    app = Main(yolo=True) if argv else Main()
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())