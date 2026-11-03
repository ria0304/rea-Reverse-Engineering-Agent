import argparse
import json
from pathlib import Path
from .analyzer import analyze_repository

def main():
    parser = argparse.ArgumentParser(prog="rea", description="Analyse a software repository.")
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze", help="Run static Phase 1 analysis.")
    analyze.add_argument("path", help="Path to a local repository.")
    analyze.add_argument("--output", "-o", help="Write JSON report to this path.")
    analyze.add_argument("--max-file-mb", type=int, default=2, help="Maximum text file size (MB).")
    args = parser.parse_args()

    if args.command == "analyze":
        report = analyze_repository(args.path, max_file_mb=args.max_file_mb)
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
            print(f"REA report written to {args.output}")
        else:
            print(rendered)

if __name__ == "__main__":
    main()
