"""Chunked inspection of the 574 MB raw file (low memory).

Writes outputs/raw_inspection.json with shape, columns, dtypes, null counts.
"""
import json
import os

import pandas as pd

os.makedirs("outputs", exist_ok=True)

rows = 0
columns = None
dtypes = None
nulls = None
for chunk in pd.read_csv("zomato.csv", chunksize=5000, low_memory=False):
    if columns is None:
        columns = list(chunk.columns)
        dtypes = {c: str(t) for c, t in chunk.dtypes.items()}
        nulls = {c: 0 for c in columns}
    rows += len(chunk)
    for c in columns:
        nulls[c] += int(chunk[c].isna().sum())

info = {"rows": rows, "cols": len(columns), "columns": columns,
        "dtypes": dtypes, "nulls": nulls}
print(json.dumps(info, indent=2))
with open("outputs/raw_inspection.json", "w") as f:
    json.dump(info, f, indent=2)
