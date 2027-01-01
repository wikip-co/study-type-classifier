from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from .classifier import classify_study_type


def _package_version() -> str:
    try:
        return version("study-type-classifier")
    except PackageNotFoundError:
        return "0.1.0"


def _emit_json(payload: dict[str, Any], *, compact: bool, stream: Any) -> None:
    if compact:
        print(json.dumps(payload, separators=(",", ":")), file=stream)
    else:
        print(json.dumps(payload, indent=2), file=stream)


def _classify_record(record: dict[str, Any]) -> dict[str, Any]:
    result = classify_study_type(
        title=str(record.get("title") or ""),
        abstract=str(record.get("abstract") or ""),
        publication_types=record.get("publication_types") or (),
        mesh_terms=record.get("mesh_terms") or (),
        body_text=str(record.get("body_text") or record.get("body_markdown") or ""),
    )
    return result.to_dict()


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--compact",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Emit compact single-line JSON output.",
    )

    parser = argparse.ArgumentParser(
        prog="study-type-classifier",
        description="Classify biomedical and scientific study types from metadata and text.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {_package_version()}")
    parser.add_argument("--compact", action="store_true", default=False, help="Emit compact JSON.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    classify_p = subparsers.add_parser(
        "classify",
        parents=[common],
        help="Classify a single study from flags or a JSON file/stdin.",
    )
    classify_p.add_argument("--title", default="", help="Paper title.")
    classify_p.add_argument("--abstract", default="", help="Paper abstract.")
    classify_p.add_argument(
        "--pub-type",
        action="append",
        default=[],
        dest="publication_types",
        help="PubMed publication type (repeatable).",
    )
    classify_p.add_argument(
        "--mesh",
        action="append",
        default=[],
        dest="mesh_terms",
        help="MeSH descriptor term (repeatable).",
    )
    classify_p.add_argument("--body-file", help="Optional path to plain-text/Markdown body file.")
    classify_p.add_argument(
        "--input-json",
        help="Path to JSON document containing title/abstract/publication_types/mesh_terms/body_text, or '-' for stdin.",
    )

    batch_p = subparsers.add_parser(
        "classify-batch",
        parents=[common],
        help="Classify a JSONL stream/file of study records.",
    )
    batch_p.add_argument(
        "input_jsonl",
        help="Path to JSONL file (one JSON object per line), or '-' for stdin.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    compact: bool = args.compact

    try:
        if args.command == "classify":
            if args.input_json:
                raw_text = (
                    sys.stdin.read()
                    if args.input_json == "-"
                    else Path(args.input_json).expanduser().read_text(encoding="utf-8")
                )
                record = json.loads(raw_text)
                if not isinstance(record, dict):
                    raise ValueError("Input JSON must be an object")
            else:
                body_text = ""
                if args.body_file:
                    body_text = Path(args.body_file).expanduser().read_text(
                        encoding="utf-8", errors="replace"
                    )
                record = {
                    "title": args.title,
                    "abstract": args.abstract,
                    "publication_types": args.publication_types,
                    "mesh_terms": args.mesh_terms,
                    "body_text": body_text,
                }
            result = _classify_record(record)
            _emit_json({"ok": True, "result": result}, compact=compact, stream=sys.stdout)
            return 0

        if args.command == "classify-batch":
            raw_lines = (
                sys.stdin.read().splitlines()
                if args.input_jsonl == "-"
                else Path(args.input_jsonl).expanduser().read_text(encoding="utf-8").splitlines()
            )
            items: list[dict[str, Any]] = []
            for line_no, line in enumerate(raw_lines, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                record = json.loads(stripped)
                if not isinstance(record, dict):
                    raise ValueError(f"Line {line_no}: JSONL item must be an object")
                classified = _classify_record(record)
                if "id" in record:
                    classified["id"] = record["id"]
                items.append(classified)
            _emit_json(
                {"ok": True, "result": {"count": len(items), "items": items}},
                compact=compact,
                stream=sys.stdout,
            )
            return 0

        raise ValueError(f"Unknown command: {args.command}")
    except Exception as exc:
        if isinstance(exc, FileNotFoundError):
            code = "file_not_found"
        elif isinstance(exc, json.JSONDecodeError):
            code = "invalid_json"
        elif isinstance(exc, ValueError):
            code = "invalid_input"
        elif isinstance(exc, OSError):
            code = "io_error"
        else:
            code = "unexpected_error"
        _emit_json({"ok": False, "code": code, "error": str(exc)}, compact=compact, stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
