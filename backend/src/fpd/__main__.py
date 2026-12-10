import argparse
import sys
from pathlib import Path

import uvicorn

from fpd.app import create_app
from fpd.projects.storage import load_project, save_project
from fpd.projects.zwtn import import_zwtn


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="ZWTN 工程数据与路径后端")
    commands = parser.add_subparsers(dest="command", required=True)
    importer = commands.add_parser("import-zwtn", help="读取已整理的 ZWTN 数据并保存工程")
    importer.add_argument("source", type=Path)
    importer.add_argument("output", type=Path)
    importer.add_argument("--geographic-datum", required=True, choices=["WGS84", "CGCS2000", "Beijing1954"])
    server = commands.add_parser("serve", help="启动本机接口，可选打开一个项目")
    server.add_argument("project", type=Path, nargs="?")
    server.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.command == "import-zwtn":
        project = import_zwtn(args.source, args.geographic_datum)
        save_project(project, args.output)
        print(f"已保存：{args.output}")
    else:
        project = load_project(args.project) if args.project is not None else None
        uvicorn.run(create_app(project, args.project), host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
