"""Run the test suite and save results and coverage reports."""

import argparse
from datetime import datetime, timezone
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent
PINNED_SLUGIFY = "8.0.4"


def version_or_none(package):
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def read_test_results(path):
    if not path.is_file():
        return None, None
    rows = []
    counts = dict.fromkeys(("passed", "failed", "errors", "skipped"), 0)
    for case in ET.parse(path).iter("testcase"):
        outcome = "passed"
        for tag, status in (("error", "errors"), ("failure", "failed"), ("skipped", "skipped")):
            if case.find(tag) is not None:
                outcome = status
                break
        counts[outcome] += 1
        row = {"name": case.get("name"), "outcome": outcome}
        for prop in case.findall("properties/property"):
            name = prop.attrib["name"]
            value = prop.attrib["value"]
            row[name] = json.loads(value) if name in {"expected", "actual"} else value
        rows.append(row)
    return counts, rows


def read_coverage_counts(path):
    if not path.is_file():
        return None
    totals = json.loads(path.read_text(encoding="utf-8"))["totals"]
    lines = totals["num_statements"]
    branches = totals["num_branches"]
    return {
        "lines_executed": totals["covered_lines"],
        "lines_measured": lines,
        "line_percent": round(100 * totals["covered_lines"] / lines, 2) if lines else None,
        "branches_executed": totals["covered_branches"],
        "branches_measured": branches,
        "branch_percent": round(100 * totals["covered_branches"] / branches, 2) if branches else None,
    }


def show_case_io(snapshot_path, rows):
    cases = json.loads(snapshot_path.read_text(encoding="utf-8"))
    ascii_only = (sys.stdout.encoding or "").lower().replace("-", "") != "utf8"
    by_id = {row["case_id"]: row for row in rows or [] if "case_id" in row}
    printed = False
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get("id"), str):
            continue
        row = by_id.get(case["id"])
        if row is None:
            continue
        if case.get("interface") == "cli":
            given = {"args": case["args"]}
        else:
            given = {"text": case["text"], "options": case.get("options", {})}
        if printed:
            print()
        print("Actual input: " + json.dumps(given, ensure_ascii=ascii_only))
        print("Expected output: " + json.dumps(row["expected"], ensure_ascii=ascii_only))
        actual = json.dumps(row["actual"], ensure_ascii=ascii_only) if "actual" in row else "Unavailable"
        print("Actual output: " + actual)
        printed = True
    return printed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("project",))
    parser.add_argument("--label", default="run", help="e.g. baseline or revised")
    parser.add_argument("--cases-file", type=Path, help="optional JSON array of project cases")
    parser.add_argument("--inputs-outputs-only", action="store_true", help="show only input, expected and actual values")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", args.label):
        parser.error("--label accepts 1–40 ASCII letters, digits, underscores or hyphens")

    packages = {
        name: version_or_none(name)
        for name in ("pytest", "pytest-cov", "coverage", "python-slugify", "text-unidecode", "Unidecode")
    }
    if not all(packages[name] for name in ("pytest", "pytest-cov", "coverage")):
        parser.error("Install the test dependencies from requirements.txt in a virtual environment.")

    case_file = args.cases_file if args.cases_file is not None else ROOT / "cases.json"
    if packages["python-slugify"] != PINNED_SLUGIFY:
        parser.error(f"Install python-slugify=={PINNED_SLUGIFY} from requirements.txt.")
    if packages["Unidecode"] is not None or packages["text-unidecode"] != "1.3":
        parser.error("Use a clean virtual environment with text-unidecode==1.3 and no Unidecode extra.")
    try:
        cases = json.loads(case_file.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        parser.error(f"Could not read project cases from {case_file}: {error}")
    if not isinstance(cases, list) or not cases:
        parser.error(f"{case_file} must contain a nonempty JSON array of test cases.")

    trial = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    run_dir = ROOT / "evidence" / f"{args.mode}-{args.label}-{trial}"
    run_dir.mkdir(parents=True, exist_ok=False)

    shutil.copyfile(case_file, run_dir / "cases.json")

    source = "slugify"
    junit = run_dir / "pytest.xml"
    cov_json = run_dir / "coverage.json"
    command = [
        sys.executable, "-m", "pytest", "tests", "-ra", "-o", "junit_family=xunit1",
        f"--junitxml={junit}",
        f"--cov={source}", "--cov-branch",
        "--cov-report=term-missing", f"--cov-report=json:{cov_json}",
    ]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["ST_CASES_FILE"] = str(run_dir / "cases.json")
    env["COVERAGE_FILE"] = str(run_dir / ".coverage")
    completed = subprocess.run(
        command, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", check=False,
    )
    (run_dir / "pytest.log").write_text(completed.stdout, encoding="utf-8")

    outcomes, rows = read_test_results(junit)
    if rows is not None:
        (run_dir / "test_results.json").write_text(
            json.dumps(rows, indent=2, ensure_ascii=True) + "\n", encoding="utf-8",
        )

    coverage = read_coverage_counts(cov_json)
    exit_code = completed.returncode
    if exit_code == 0 and (outcomes is None or not outcomes["passed"] or coverage is None):
        exit_code = 2

    summary = {
        "mode": args.mode,
        "label": args.label,
        "timestamp_utc": trial,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "packages": packages,
        "command": command,
        "coverage_source": source,
        "pytest_exit_code": completed.returncode,
        "collector_exit_code": exit_code,
        "pytest_outcomes": outcomes,
        "coverage_counts": coverage,
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
    )
    if args.inputs_outputs_only:
        printed = show_case_io(run_dir / "cases.json", rows)
        if not printed:
            print(f"No case results were available. See {run_dir / 'pytest.log'}", file=sys.stderr)
    else:
        print(completed.stdout, end="")
        print(f"Evidence saved to {run_dir}")
        if completed.returncode == 0 and exit_code != 0:
            print("The run did not produce required reports and at least one passing test.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
