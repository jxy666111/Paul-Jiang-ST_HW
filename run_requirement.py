"""Run the tests for a selected requirement."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent


def custom_case(args, group, parser):
    if group.get("preset_only"):
        parser.error(f"{args.requirement} does not support custom command-line cases")
    if args.text is None or args.expected is None:
        parser.error("custom mode requires both --text and --expected")
    supplied = {
        name for name in ("length", "separator", "keep_case", "whole_words")
        if getattr(args, name) is not None
    }
    invalid = supplied.difference(group["allowed"])
    if invalid:
        flags = ", ".join("--" + name.replace("_", "-") for name in sorted(invalid))
        parser.error(f"{args.requirement} does not use {flags}")
    if args.length is not None and args.length <= 0:
        parser.error("--length must be a positive integer")
    if args.requirement in {"R03", "R04"} and args.length is None:
        parser.error(f"{args.requirement} needs --length in custom mode")
    if args.whole_words is not None and args.length is None:
        parser.error("--whole-words and --no-whole-words need --length")

    case = {
        "id": args.requirement + "-CUSTOM",
        "requirement_id": args.requirement,
        "interface": group["interface"],
        "technique": group["method"],
        "reason": "User-selected input and independently supplied expected output.",
    }
    if group["interface"] == "cli":
        flags = ["--max-length", str(args.length)] if args.length is not None else []
        if args.whole_words:
            flags.append("--word-boundary")
        case["args"] = [*flags, "--", args.text]
        case["expected"] = {"exit_code": 0, "stdout": args.expected + "\n"}
        return case

    options = {}
    if args.length is not None:
        options["max_length"] = args.length
    if args.requirement == "R04":
        options["word_boundary"] = True if args.whole_words is None else args.whole_words
    if args.separator is not None:
        options["separator"] = args.separator
    if args.keep_case is not None:
        options["lowercase"] = not args.keep_case
    case.update(text=args.text, options=options, expected=args.expected)
    return case


def main():
    catalog = json.loads((ROOT / "requirement_menu.json").read_text(encoding="utf-8"))
    all_cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    groups = {code: [] for code in catalog}
    for case in all_cases:
        groups[case["requirement_id"]].append(case)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requirement", nargs="?", type=str.upper, choices=tuple(catalog))
    parser.add_argument("--list", action="store_true", help="show requirements and case counts")
    parser.add_argument("--verbose", action="store_true", help="show the full pytest and coverage log")
    parser.add_argument("--text", help="your input text; use --text= for an empty string")
    parser.add_argument("--expected", help="your expected output; use --expected= for empty")
    parser.add_argument("--length", type=int, help="positive maximum length for R03, R04 or R05")
    parser.add_argument("--separator", help="custom output separator for R02")
    parser.add_argument("--keep-case", action=argparse.BooleanOptionalAction, help="keep letter case for R02")
    parser.add_argument("--whole-words", action=argparse.BooleanOptionalAction, help="preserve whole words for R04 or R05")
    args = parser.parse_args()

    has_custom = any(
        getattr(args, field) is not None
        for field in ("text", "expected", "length", "separator", "keep_case", "whole_words")
    )
    if args.list or args.requirement is None:
        if has_custom or args.requirement is not None:
            parser.error("select one requirement with no --list flag to run tests")
        for code, group in catalog.items():
            print(f"{code}  {group['title']} ({len(groups[code])} test cases)")
        return 0

    group = catalog[args.requirement]
    cases = [custom_case(args, group, parser)] if has_custom else groups[args.requirement]
    label = args.requirement + ("-custom" if has_custom else "-preset")
    if args.verbose:
        print(f"{args.requirement} {group['title']} - {len(cases)} case(s)", flush=True)
    with tempfile.TemporaryDirectory(prefix="st-cases-") as scratch:
        case_path = Path(scratch) / "cases.json"
        case_path.write_text(json.dumps(cases, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        command = [
            sys.executable, str(ROOT / "collect_evidence.py"), "project",
            "--label", label, "--cases-file", str(case_path),
        ]
        if not args.verbose:
            command.append("--inputs-outputs-only")
        return subprocess.run(command, cwd=ROOT, check=False).returncode
if __name__ == "__main__":
    raise SystemExit(main())
