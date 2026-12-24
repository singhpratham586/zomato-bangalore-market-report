"""Build dashboard/index.html (one self-contained page, Zomato red + white).

Reads data/zomato_clean.csv and writes dashboard/index.html with plotly.js inlined,
so the page works offline in any browser.
"""
import json
import os

import pandas as pd
from plotly.offline import get_plotlyjs

BANDS = ["Under 300", "300-600", "600-1000", "1000+"]
PICK = {"area": "Koramangala 5th Block", "cuisine": "Italian", "band": "600-1000"}

rest = pd.read_csv("data/zomato_clean.csv")


def r2(v):
    if v is None or pd.isna(v):
        return None
    return round(float(v), 2)


def agg_group(sub, name):
    rated = sub["rating"].dropna()
    out = {
        "loc": name,
        "n": int(len(sub)),
        "rated": int(len(rated)),
        "avg_rating": r2(rated.mean()) if len(rated) else None,
        "median_cost": None if sub["cost_for_two"].notna().sum() == 0 else float(sub["cost_for_two"].median()),
        "pct_online": round(float((sub["online_order"] == "Yes").mean() * 100), 1) if len(sub) else 0.0,
        "median_votes": None if sub["votes"].notna().sum() == 0 else float(sub["votes"].median()),
    }
    bands = []
    for b in BANDS:
        s = sub[sub["price_band"] == b]
        r = s["rating"].dropna()
        bands.append({
            "band": b,
            "n": int(len(s)),
            "avg_rating": r2(r.mean()) if len(r) else None,
            "pct_online": round(float((s["online_order"] == "Yes").mean() * 100), 1) if len(s) else None,
            "median_votes": None if s["votes"].notna().sum() == 0 else float(s["votes"].median()),
        })
    online = {}
    for k in ("Yes", "No"):
        s = sub[sub["online_order"] == k]
        r = s["rating"].dropna()
        online[k] = {
            "n": int(len(s)),
            "rated": int(len(r)),
            "avg_rating": r2(r.mean()) if len(r) else None,
            "median_votes": None if s["votes"].notna().sum() == 0 else float(s["votes"].median()),
            "ratings": [round(float(x), 2) for x in r.tolist()],
        }
    c = sub.dropna(subset=["cuisines"]).copy()
    c["cuisine"] = c["cuisines"].str.strip().str.split(",")
    c = c.explode("cuisine")
    c["cuisine"] = c["cuisine"].str.strip().str.title()
    g = (c.groupby("cuisine")
         .agg(n=("name", "size"), avg_rating=("rating", "mean"),
              rated=("rating", "count"), median_cost=("cost_for_two", "median"))
         .reset_index())
    g = g[g["n"] >= 2]
    out["cuisines"] = [{
        "cuisine": row.cuisine,
        "n": int(row.n),
        "avg_rating": r2(row.avg_rating),
        "rated": int(row.rated),
        "median_cost": None if pd.isna(row.median_cost) else float(row.median_cost),
    } for row in g.itertuples()]
    out["bands"] = bands
    out["online"] = online
    return out


city = agg_group(rest, "All Bengaluru")
locations = [agg_group(sub, loc)
             for loc, sub in rest.dropna(subset=["location"]).groupby("location")]

scatter_locs = [l for l in locations if l["n"] >= 30 and l["avg_rating"] is not None]
counts = sorted(l["n"] for l in scatter_locs)
count_median = counts[len(counts) // 2]
ratings = [l["avg_rating"] for l in scatter_locs]
ny = len(counts)
refs = {
    "min_scatter": 30,
    "count_median": count_median,
    "xmin": round(min(counts) * 0.85, 1),
    "xmax": round(max(counts) * 1.35, 1),
    "ymin": round(min(ratings) - 0.06, 2),
    "ymax": round(max(ratings) + 0.08, 2),
    "rating_min": round(min(ratings) - 0.05, 2),
    "rating_max": round(max(ratings) + 0.02, 2),
    "max_cost": max(l["median_cost"] for l in scatter_locs if l["median_cost"]),
    "cuisine_min": 5,
    "cuisine_rmin": 3.4,
    "cuisine_rmax": 4.3,
    "ny": ny,
}

payload = {"city": city, "locations": locations, "bands": BANDS, "pick": PICK, "refs": refs}

with open("dashboard/template.html", encoding="utf-8") as f:
    template = f.read()
html = template.replace("/*__PLOTLYJS__*/", get_plotlyjs())
html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
assert "__PAYLOAD__" not in html and "/*__PLOTLYJS__*/" not in html
os.makedirs("dashboard", exist_ok=True)
with open("dashboard/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("wrote dashboard/index.html", round(len(html) / 1024 / 1024, 2), "MB")
print("locations:", len(locations), "| scatter points:", len(scatter_locs),
      "| refs:", refs)

# keep the aggregated tables next to the dashboard too (for Power BI import)
with open("data/dashboard_payload.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
