#!/usr/bin/env python3
"""Simulated sensor read and threshold state logic (Task 02).

Synthetic practice data only.

VirtualSensor.read() returns the next row of a CSV file, the way a polled
sensor returns its next sample. Each valid reading is classified against its
own threshold. An event is recorded when the state changes between two
consecutive valid readings. Invalid readings are rejected, never filled, and
do not change the current state.

Usage:
    python3 simulator.py <input.csv> [--out-dir DIR]

Outputs (default DIR = output/):
    state_log.csv  one row per reading: sample_id, timestamp, state, note
    events.csv     one row per state change: sample_id, timestamp, from_state, to_state
"""
import csv
import os
import sys

FIELDS = ["sample_id", "timestamp", "sensor", "value", "threshold", "status"]
SENSORS = {"voltage", "current", "temperature"}
VALUE_RANGE = (0, 100)       # assumption A3 in README
THRESHOLD_RANGE = (0, 100)   # assumption A3 in README

OK = "OK"              # value < threshold
AT_LIMIT = "AT_LIMIT"  # value == threshold
ALARM = "ALARM"        # value > threshold
INVALID = "INVALID"    # reading rejected; not classified; state unchanged


class VirtualSensor:
    """Simulated sensor. read() returns the next sample, or None at end of data."""

    def __init__(self, path):
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                raise ValueError("empty input: no header row")
            header = [h.strip() for h in reader.fieldnames]
            if header != FIELDS:
                raise ValueError(f"header mismatch: expected {FIELDS}, got {header}")
            self._rows = [
                {k.strip(): (v or "").strip() for k, v in row.items()}
                for row in reader
            ]
        if not self._rows:
            raise ValueError("no data rows after header")
        self._pos = 0

    def read(self):
        if self._pos >= len(self._rows):
            return None
        row = self._rows[self._pos]
        self._pos += 1
        return row


def validate(sample):
    """Return a rejection reason, or None if valid. Never fills a missing value."""
    if sample["sensor"] not in SENSORS:
        return f"unknown sensor '{sample['sensor']}'"
    for name, (lo, hi) in (("value", VALUE_RANGE), ("threshold", THRESHOLD_RANGE)):
        raw = sample[name]
        if raw == "":
            return f"{name} missing"
        try:
            num = int(raw)
        except ValueError:
            return f"{name} not an integer: '{raw}'"
        if not lo <= num <= hi:
            return f"{name} {num} outside {lo}-{hi}"
    return None


def classify(value, threshold):
    if value > threshold:
        return ALARM
    if value == threshold:
        return AT_LIMIT
    return OK


def run(path):
    """Run the simulated read loop over a file. Returns (readings, events)."""
    sensor = VirtualSensor(path)
    readings, events = [], []
    prev_state = None
    while True:
        sample = sensor.read()
        if sample is None:
            break
        sid, ts = sample["sample_id"], sample["timestamp"]
        reason = validate(sample)
        if reason:
            readings.append({"sample_id": sid, "timestamp": ts, "state": INVALID, "note": reason})
            continue
        state = classify(int(sample["value"]), int(sample["threshold"]))
        readings.append({"sample_id": sid, "timestamp": ts, "state": state, "note": ""})
        if prev_state is not None and state != prev_state:
            events.append({"sample_id": sid, "timestamp": ts,
                           "from_state": prev_state, "to_state": state})
        prev_state = state
    return readings, events


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    out_dir = "output"
    if "--out-dir" in argv:
        out_dir = argv[argv.index("--out-dir") + 1]
    try:
        readings, events = run(path)
    except (ValueError, OSError) as e:
        print(f"ERROR: {e}")
        return 1
    os.makedirs(out_dir, exist_ok=True)
    write_csv(os.path.join(out_dir, "state_log.csv"), readings,
              ["sample_id", "timestamp", "state", "note"])
    write_csv(os.path.join(out_dir, "events.csv"), events,
              ["sample_id", "timestamp", "from_state", "to_state"])
    counts = {s: sum(1 for r in readings if r["state"] == s)
              for s in (OK, AT_LIMIT, ALARM, INVALID)}
    print(f"input={path} readings={len(readings)} counts={counts} events={len(events)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
