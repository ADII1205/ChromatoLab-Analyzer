"""Analyze synthetic concentration–response CSVs exported by ChromatoLab."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, asdict
import json
import math
from pathlib import Path
import sys
from typing import TextIO

FIELDS = ("run_model", "condition", "concentration_virtual_nM", "peak_percent_reference")
MAX_ROWS = 10000


@dataclass(frozen=True)
class Observation:
    concentration: float
    response: float


@dataclass(frozen=True)
class Estimate:
    condition: str
    observations: int
    observed_min: float
    observed_max: float
    ec50_virtual_nm: float | None
    reason: str


def load_export(stream: TextIO) -> tuple[str, dict[str, list[Observation]]]:
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames != list(FIELDS):
        raise ValueError("Expected the four-column ChromatoLab acquisition export.")
    model = ""
    groups: dict[str, list[Observation]] = {}
    for line, row in enumerate(reader, start=2):
        if line > MAX_ROWS + 1 or None in row or any(row.get(k) is None for k in FIELDS):
            raise ValueError(f"Row {line}: unexpected CSV size or shape.")
        batch, label = row["run_model"].strip(), row["condition"].strip()
        if batch not in {"graded", "competitive", "partial"} or not label or len(label) > 120:
            raise ValueError(f"Row {line}: invalid model or condition.")
        if model and batch != model:
            raise ValueError(f"Row {line}: do not mix different models in one export.")
        model = batch
        try:
            concentration = float(row["concentration_virtual_nM"])
            response = float(row["peak_percent_reference"])
        except ValueError as exc:
            raise ValueError(f"Row {line}: expected numeric measurements.") from exc
        if not math.isfinite(concentration) or not 0.01 <= concentration <= 100000:
            raise ValueError(f"Row {line}: concentration must be finite and within the training range.")
        if not math.isfinite(response) or not 0 <= response <= 105:
            raise ValueError(f"Row {line}: response must be 0–105% of reference.")
        groups.setdefault(label, []).append(Observation(concentration, response))
    if not groups:
        raise ValueError("No acquisitions found.")
    return model, groups


def estimate(label: str, observations: list[Observation]) -> Estimate:
    by_concentration: dict[float, list[float]] = {}
    for point in observations:
        by_concentration.setdefault(point.concentration, []).append(point.response)
    data = sorted((x, math.fsum(r) / len(r)) for x, r in by_concentration.items())
    lo, hi = min(y for _, y in data), max(y for _, y in data)
    def empty(reason: str) -> Estimate:
        return Estimate(label, len(observations), lo, hi, None, reason)
    if len(data) < 6 or data[-1][0] / data[0][0] < 100 or hi - lo < 5:
        return empty("Insufficient concentration or response range")
    if data[0][1] > hi * 0.18 or data[-2][1] < hi * 0.83:
        return empty("Low and high response regions are not sufficiently covered")
    mid = (lo + hi) / 2
    crossings: set[float] = {x for x, y in data if y == mid}
    for (x1, y1), (x2, y2) in zip(data, data[1:]):
        if min(y1, y2) < mid < max(y1, y2):
            fraction = (mid - y1) / (y2 - y1)
            crossings.add(10 ** (math.log10(x1) + fraction * (math.log10(x2) - math.log10(x1))))
    if len(crossings) != 1:
        return empty("Midpoint is not uniquely bracketed")
    return Estimate(label, len(observations), lo, hi, crossings.pop(),
                    "Log-axis interpolation of observed midpoint; not a fitted EC50")


def analyze(stream: TextIO) -> dict:
    model, groups = load_export(stream)
    rows = [estimate(label, data) for label, data in groups.items()]
    usable = [x.ec50_virtual_nm for x in rows if x.ec50_virtual_nm is not None]
    ratio = usable[1] / usable[0] if len(rows) == len(usable) == 2 else None
    return {"training_only": True, "model": model, "conditions": [asdict(x) for x in rows],
            "second_to_first_ec50_ratio": ratio}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="ChromatoLab acquisition CSV")
    args = parser.parse_args(argv)
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            print(json.dumps(analyze(stream), indent=2, allow_nan=False))
    except (ValueError, OSError, csv.Error) as exc:
        print(f"Cannot analyze: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
