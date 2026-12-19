# Task 02 – Simulate firmware (Embedded Systems Internship, practice project)

All data here is **synthetic/fictional**. No real accounts, credentials, personal information, or production systems are used.

## What the simulator does
- **Simulated read:** `VirtualSensor.read()` returns the next row of a CSV, the way a polled sensor returns its next sample.
- **Threshold state logic:** each valid reading is classified against its own threshold:
  - `ALARM`: value > threshold
  - `AT_LIMIT`: value == threshold
  - `OK`: value < threshold
- **Events:** an event is recorded whenever the state changes between two consecutive valid readings.
- **Rejection:** a reading with a missing value, an out-of-range value, a non-integer, or an unknown sensor is marked `INVALID`. It is never filled, and it does not change the current state.

## Contents
```
task02/
├── README.md
├── input/
│   ├── original/
│   │   ├── practice-data.csv          supplied input, unchanged (24 rows)
│   │   ├── mock-input.json            same 24 records in JSON (checked against the CSV by run_tests.py)
│   │   ├── data-dictionary.csv        supplied field descriptions
│   │   └── validation-template.csv    supplied test template
│   └── synthetic/                     labeled synthetic test inputs
│       ├── SYNTHETIC_T02a_empty.csv
│       ├── SYNTHETIC_T02b_missing_value.csv
│       └── SYNTHETIC_T03_constraint_violation.csv
├── work/
│   ├── practice-data.working.csv      working copy (no changes made)
│   ├── simulator.py                   SIMULATOR CODE (main deliverable)
│   └── run_tests.py                   runs the validation cases
└── output/
    ├── state_log.csv                  one row per reading (from simulator run)
    ├── events.csv                     one row per state change
    ├── validation_results.csv         test cases: expected, observed, pass/fail, evidence
    └── validation_log.txt             full test output
```

## Tools
- Python 3, standard library only (`csv`, `json`, `os`, `sys`).

## Steps to reproduce
Run from the `task02` folder.

1. Run the simulator on the normal input:
   `python3 work/simulator.py input/original/practice-data.csv`
   Expected: `readings=24 counts={'OK': 11, 'AT_LIMIT': 0, 'ALARM': 13, 'INVALID': 0} events=13`
2. Run the full validation suite:
   `python3 work/run_tests.py`
   Expected: `SUMMARY: 4/4 PASS`, exit code 0.
3. Compare `output/validation_results.csv` and `output/validation_log.txt` with the expected values in section "Validation" below.

## Original-to-output workflow
1. **Original:** `input/original/practice-data.csv` is kept unchanged. Its SHA-256 is `6f5d8d56d99f12ff550b38f4541d94d1ff35ab2aa442d00bc5d5c5357cc0eaea`.
2. **Working copy:** `work/practice-data.working.csv` is copied from the original before any change. It is identical to the original, because no data was changed.
3. **Simulate:** `work/simulator.py` reads the input one row at a time and writes `output/state_log.csv` and `output/events.csv`.
4. **Validate:** `work/run_tests.py` runs the simulator on the original and on each synthetic test input. It writes `output/validation_results.csv` and `output/validation_log.txt`.

No values in the original file were modified, filled, or removed. Invalid synthetic inputs are flagged, not repaired.

## Assumptions
- **A1** Units for `value` and `threshold` are not defined in the source. They are treated as dimensionless practice values (same as Task 01).
- **A2** Valid ranges are 0–100 for `value` and `threshold`. This is a chosen constraint, not a sourced specification. Observed data is within it (value 6–92, threshold 40–60).
- **A3** `status` (`open`, `pending`, `closed`) is carried through the input but does not affect the state logic. The task asks for read and threshold state logic only.
- **A4** Rows are read in file order. `timestamp` is taken from the data as recorded, not from a real clock. The simulation runs as fast as the loop allows.
- **A5** The first valid reading sets the starting state and is not an event.

## Validation
Expected values were calculated by hand from `practice-data.csv` before the simulator was run.

| test_id | Case | Expected | Observed | Result |
|---|---|---|---|---|
| T01 | Normal input, 24 rows | OK=11, AT_LIMIT=0, ALARM=13, INVALID=0; 13 state changes; first event SAMPLE-0003 OK→ALARM; mock JSON matches CSV | Same | PASS |
| T02a | Empty input (0 bytes) | Rejected with explicit error | `ValueError: empty input: no header row` | PASS |
| T02b | SAMPLE-0005 value blank | SAMPLE-0005 INVALID "value missing", not filled; OK=10, ALARM=13, INVALID=1; 13 state changes | Same | PASS |
| T03 | SAMPLE-0002 value 250; SAMPLE-0007 sensor "pressure" | Both INVALID with reasons; OK=10, ALARM=12, INVALID=2; 13 state changes | Same | PASS |

Evidence: `output/validation_log.txt`, `output/validation_results.csv`, `output/state_log.csv`, `output/events.csv`.

## Limitations
- **No hysteresis or debounce.** A value that moves around its threshold will produce an event on every crossing. Real firmware often adds a deadband, but the task did not ask for it.
- **Simulation only.** There is no real sensor, bus, timing, or interrupt. "Read" means reading the next CSV row.
- **Small data set.** 24 records and three test inputs. The logic has not been checked on large or real data.
- **Units not defined** in the source (A1).
- **Range limits are assumptions** (A2), not specified values.
- **`status` is not used** in the logic (A3).
