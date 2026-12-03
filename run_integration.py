"""Run the integration cases from the saved project inputs and export their observations."""

import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent


def run_suite():
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    selected = [
        case for case in cases
        if case.get("interface") == "traced_slugify" or case["requirement_id"] in {"R07", "R09"}
    ]
    if not selected:
        raise ValueError("No integration cases found in cases.json.")

    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "integration.json"
        snapshot.write_text(json.dumps(selected, ensure_ascii=False), encoding="utf-8")
        run = subprocess.run(
            [sys.executable, "collect_evidence.py", "project", "--label", "integration",
             "--cases-file", str(snapshot)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
    marker = "Evidence saved to "
    saved = [line[len(marker):] for line in run.stdout.splitlines() if line.startswith(marker)]
    if not saved:
        raise RuntimeError(run.stdout or "The collector did not produce an evidence directory.")

    run_dir = Path(saved[-1])
    results_file = run_dir / "test_results.json"
    if not results_file.exists():
        raise RuntimeError(run.stdout)
    rows = json.loads(results_file.read_text(encoding="utf-8"))
    by_id = {row["case_id"]: row for row in rows if "case_id" in row}
    csv_path = run_dir / "integration_results.csv"
    passed = 0

    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["case_id", "input_text", "options", "expected", "actual", "outcome"])
        for case in selected:
            row = by_id.get(case["id"], {})
            options = json.dumps(case.get("options", {}), ensure_ascii=False)
            expected = json.dumps(case["expected"], ensure_ascii=False)
            actual = json.dumps(row["actual"], ensure_ascii=False) if "actual" in row else "Unavailable"
            outcome = row.get("outcome", "unavailable")
            writer.writerow([case["id"], case["text"], options, expected, actual, outcome])
            passed += outcome == "passed"
            print(f"{case['id']}  {outcome.upper()}")
            print(f"  Input: {case['text']!r}  Options: {options}")
            print(f"  Expected: {expected}")
            print(f"  Actual:   {actual}")

    print(f"\n{passed}/{len(selected)} integration cases passed.")
    print(f"Results CSV: {csv_path}")
    if run.returncode or passed != len(selected):
        raise RuntimeError(f"Integration run incomplete or failed. See {run_dir / 'pytest.log'}")
    return run_dir


if __name__ == "__main__":
    run_suite()
