#!/usr/bin/env python3
"""Run the validation cases for the Task 02 simulator.

Expected values were worked out by hand from practice-data.csv BEFORE the
simulator was run:
  - 24 readings. 13 are ALARM, 11 are OK, 0 are AT_LIMIT.
  - 13 state changes. The first is SAMPLE-0003 OK -> ALARM.
  - Blanking SAMPLE-0005's value makes it INVALID. The state is unchanged,
    so OK drops to 10 and the event count stays at 13.
  - Rejecting SAMPLE-0002 (value 250) and SAMPLE-0007 (sensor pressure)
    gives OK 10, ALARM 12, INVALID 2, and still 13 events.

Writes output/validation_results.csv and output/validation_log.txt.
Run from the task02 folder:  python3 work/run_tests.py
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import simulator as sim  # noqa: E402

ORIGINAL = os.path.join(BASE, "input", "original", "practice-data.csv")
MOCK_JSON = os.path.join(BASE, "input", "original", "mock-input.json")
EMPTY = os.path.join(BASE, "input", "synthetic", "SYNTHETIC_T02a_empty.csv")
MISSING = os.path.join(BASE, "input", "synthetic", "SYNTHETIC_T02b_missing_value.csv")
VIOLATION = os.path.join(BASE, "input", "synthetic", "SYNTHETIC_T03_constraint_violation.csv")

rows_out = []
log = []


def counts(readings):
    return {s: sum(1 for r in readings if r["state"] == s)
            for s in (sim.OK, sim.AT_LIMIT, sim.ALARM, sim.INVALID)}


def fmt(c):
    return f"OK={c['OK']} AT_LIMIT={c['AT_LIMIT']} ALARM={c['ALARM']} INVALID={c['INVALID']}"


def record(tid, case, expected, observed, passed, evidence):
    rows_out.append({
        "test_id": tid,
        "test_case": case,
        "expected": expected,
        "observed": observed,
        "pass_fail": "PASS" if passed else "FAIL",
        "evidence": evidence,
    })
    log.append(f"[{tid}] {case}: {'PASS' if passed else 'FAIL'}")
    log.append(f"    expected: {expected}")
    log.append(f"    observed: {observed}")
    log.append(f"    evidence: {evidence}")
    log.append("")


def t01():
    readings, events = sim.run(ORIGINAL)
    c = counts(readings)
    exp_c = {"OK": 11, "AT_LIMIT": 0, "ALARM": 13, "INVALID": 0}
    first = events[0] if events else {}
    first_ok = first.get("sample_id") == "SAMPLE-0003" and first.get("to_state") == sim.ALARM
    with open(MOCK_JSON, encoding="utf-8") as f:
        mock = json.load(f)
    with open(ORIGINAL, newline="", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    mock_match = len(mock) == len(csv_rows) and all(
        all(str(m[k]) == r[k] for k in r) for m, r in zip(mock, csv_rows))
    passed = c == exp_c and len(events) == 13 and first_ok and mock_match
    record(
        "T01", "Normal input (practice-data.csv, 24 rows)",
        "OK=11 AT_LIMIT=0 ALARM=13 INVALID=0; 13 state changes; first event SAMPLE-0003 OK->ALARM",
        f"{fmt(c)}; {len(events)} state changes; first event {first.get('sample_id')} "
        f"{first.get('from_state')}->{first.get('to_state')}",
        passed,
        f"output/state_log.csv and output/events.csv from run; mock-input.json matches CSV: {mock_match}",
    )


def t02a():
    try:
        sim.run(EMPTY)
        passed, observed = False, "no error raised"
    except ValueError as e:
        passed, observed = True, f"ValueError: {e}"
    record(
        "T02a", "Empty input file (0 bytes)",
        "Rejected with an explicit error; no readings produced",
        observed, passed,
        "input/synthetic/SYNTHETIC_T02a_empty.csv (labeled synthetic)",
    )


def t02b():
    readings, events = sim.run(MISSING)
    c = counts(readings)
    bad = [r for r in readings if r["state"] == sim.INVALID]
    row_ok = (len(bad) == 1 and bad[0]["sample_id"] == "SAMPLE-0005"
              and bad[0]["note"] == "value missing")
    exp_c = {"OK": 10, "AT_LIMIT": 0, "ALARM": 13, "INVALID": 1}
    passed = c == exp_c and row_ok and len(events) == 13
    record(
        "T02b", "Missing value (SAMPLE-0005 value blank)",
        "SAMPLE-0005 flagged INVALID 'value missing', not filled; OK=10 ALARM=13 INVALID=1; 13 state changes",
        f"{fmt(c)}; {len(events)} state changes; INVALID note: "
        f"{bad[0]['note'] if bad else 'none'}",
        passed,
        "input/synthetic/SYNTHETIC_T02b_missing_value.csv (labeled synthetic)",
    )


def t03():
    readings, events = sim.run(VIOLATION)
    c = counts(readings)
    bad = {r["sample_id"]: r["note"] for r in readings if r["state"] == sim.INVALID}
    notes_ok = (bad.get("SAMPLE-0002", "").startswith("value 250 outside")
                and bad.get("SAMPLE-0007") == "unknown sensor 'pressure'")
    exp_c = {"OK": 10, "AT_LIMIT": 0, "ALARM": 12, "INVALID": 2}
    passed = c == exp_c and notes_ok and len(events) == 13
    record(
        "T03", "Constraint violation (value 250; sensor 'pressure')",
        "SAMPLE-0002 INVALID 'value 250 outside 0-100'; SAMPLE-0007 INVALID 'unknown sensor'; "
        "OK=10 ALARM=12 INVALID=2; 13 state changes",
        f"{fmt(c)}; {len(events)} state changes; notes: {bad}",
        passed,
        "input/synthetic/SYNTHETIC_T03_constraint_violation.csv (labeled synthetic)",
    )


def write_outputs():
    out = os.path.join(BASE, "output")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "validation_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["test_id", "test_case", "expected", "observed",
                                          "pass_fail", "evidence"])
        w.writeheader()
        w.writerows(rows_out)
    with open(os.path.join(out, "validation_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")


def main():
    t01()
    t02a()
    t02b()
    t03()
    write_outputs()
    passed = sum(1 for r in rows_out if r["pass_fail"] == "PASS")
    print("\n".join(log))
    print(f"SUMMARY: {passed}/{len(rows_out)} PASS")
    return 0 if passed == len(rows_out) else 1


if __name__ == "__main__":
    sys.exit(main())
