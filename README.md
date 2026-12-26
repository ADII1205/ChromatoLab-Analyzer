# ChromatoLab Analyzer

A dependency-free Python CLI that reads the real CSV format exported by [ChromatoLab’s pharmacology simulator](https://chromatolab-pharm.vercel.app/pharmacology.html). Compare peak responses and apparent EC₅₀ estimates for model conditions, with a check that rejects insufficient or ambiguous ranges. All sample data is synthetic.

```sh
python analyzer.py examples/competitive.csv
python -m unittest -v
```

Python 3.10+. The bundled example produces a roughly 3.8× shift with a similar observed upper response. Identical concentrations are averaged. Apparent EC₅₀ is interpolated around the observed midpoint on a log axis; no curve fit or clinical inference is implied. JSON is printed to stdout for reproducible lab reports.

## Input and output contract

The CSV header must be exactly:

```csv
run_model,condition,concentration_virtual_nM,peak_percent_reference
```

Use one model per file (`graded`, `competitive`, or `partial`), at most 10,000 observations, a nonempty condition label, concentrations between 0.01 and 100,000 virtual nM, and responses between 0 and 105 percent. Invalid files return exit status 2 and an error on stderr.

The JSON output includes `training_only`, `model`, and a `conditions` array with observation counts, observed extrema, estimated midpoint (`ec50_virtual_nm`), and a `reason`. A null midpoint is a valid result when coverage is insufficient or the crossing is ambiguous; it is not zero. For each condition, the estimator requires at least six distinct concentrations spanning at least 100-fold and a response range of at least five percentage points after averaging replicates. These are necessary, not sufficient, criteria: the low and high response regions must also be covered and the midpoint crossing must be unique. `second_to_first_ec50_ratio` is always included: it is numeric when exactly two conditions both have estimates, in first-appearance order in the CSV, and `null` otherwise.

Save a reproducible report with `python analyzer.py examples/competitive.csv > report.json`. The estimates are training-model summaries, not clinical or experimental drug potency measurements.
