# ChromatoLab Analyzer

A dependency-free Python CLI that reads the real CSV format exported by [ChromatoLab’s pharmacology simulator](https://chromatolab-pharm.vercel.app/pharmacology.html). Compare peak responses and apparent EC₅₀ estimates for model conditions, with a check that rejects insufficient or ambiguous ranges. All sample data is synthetic.

```sh
python analyzer.py examples/competitive.csv
python -m unittest -v
```

Python 3.10+. The bundled example produces a roughly 3.8× shift with a similar observed upper response. Identical concentrations are averaged. Apparent EC₅₀ is interpolated around the observed midpoint on a log axis; no curve fit or clinical inference is implied. JSON is printed to stdout for reproducible lab reports.
