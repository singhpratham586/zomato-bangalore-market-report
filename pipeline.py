"""Clean the Zomato Bangalore data and write analysis tables for the dashboard.

Inputs : zomato.csv (raw Kaggle file, 51,717 rows x 17 columns)
Outputs: data/zomato_full_clean.csv  - one row per listing (listed_in type kept)
         data/zomato_clean.csv       - one row per name + address (restaurant table)
         data/area_stats.csv
         data/cuisine_stats.csv
         data/price_band_stats.csv
         outputs/summary.json
"""
import json
import os

import numpy as np
import pandas as pd

os.makedirs("data", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

# ------------------------------------------------------------------ load
# The raw file is 574 MB because of url, phone, reviews_list and menu_item.
# Read only the columns the analysis needs.
USE_COLS = [
    "address", "name", "online_order", "book_table", "rate", "votes",
    "location", "rest_type", "cuisines", "approx_cost(for two people)",
    "listed_in(type)", "listed_in(city)",
]
df = pd.read_csv("zomato.csv", usecols=USE_COLS)
print("loaded shape:", df.shape)

# --------------------------------------------------------------- cleaning
df = df.rename(columns={
    "approx_cost(for two people)": "cost_for_two",
    "listed_in(type)": "listed_in_type",
    "listed_in(city)": "listed_in_city",
})

# rating: "4.1/5" -> 4.1, "NEW" and "-" -> NaN
df["rate"] = (df["rate"].astype(str).str.strip()
              .replace({"NEW": np.nan, "-": np.nan, "nan": np.nan})
              .str.replace("/5", "", regex=False))
df["rate"] = pd.to_numeric(df["rate"], errors="coerce")
df = df.rename(columns={"rate": "rating"})

# cost: "1,200" -> 1200
df["cost_for_two"] = pd.to_numeric(
    df["cost_for_two"].astype(str).str.replace(",", "", regex=False),
    errors="coerce",
)
df["votes"] = pd.to_numeric(df["votes"], errors="coerce")

print("clean full shape:", df.shape)
print("missing ratings:", int(df["rating"].isna().sum()))
print("missing cost:", int(df["cost_for_two"].isna().sum()))

# listed_in_type values per restaurant
print("listing types:", sorted(df["listed_in_type"].dropna().unique().tolist()))

# ------------------------------------------- restaurant table (dedupe)
# One restaurant = one name + address. listed_in_type splits a restaurant
# across several rows ("Delivery", "Dine-out", ...), so drop duplicates on
# name + address, keeping the first listing row.
rest = (df.sort_values(["name", "address", "listed_in_type"])
          .drop_duplicates(subset=["name", "address"], keep="first")
          .reset_index(drop=True))
print("full rows:", len(df), "| unique name+address:", len(rest),
      "| exact full duplicates:", int(df.duplicated().sum()))

# price band on both tables (used by the dashboard and the notebook)
bins = [0, 300, 600, 1000, np.inf]
labels = ["Under 300", "300-600", "600-1000", "1000+"]
for frame in (df, rest):
    frame["price_band"] = pd.cut(frame["cost_for_two"], bins=bins,
                                 labels=labels, right=False)

df.to_csv("data/zomato_full_clean.csv", index=False)
rest.to_csv("data/zomato_clean.csv", index=False)

# ------------------------------------------------------- online vs offline
on_off = rest.groupby("online_order").agg(
    restaurants=("name", "size"),
    avg_rating=("rating", "mean"),
    median_votes=("votes", "median"),
    avg_votes=("votes", "mean"),
)
print("\nonline vs offline (restaurant table):\n", on_off.round(2))
on_off.to_csv("data/online_vs_offline.csv")

# ------------------------------------------------------------- area stats
valid = rest.dropna(subset=["location"])
area = valid.groupby("location").agg(
    restaurants=("name", "size"),
    avg_rating=("rating", "mean"),
    rated=("rating", "count"),
    median_cost=("cost_for_two", "median"),
    pct_online=("online_order", lambda s: (s == "Yes").mean() * 100),
    median_votes=("votes", "median"),
).reset_index()
area.to_csv("data/area_stats.csv", index=False)
print("\nlocations:", len(area))

# ---------------------------------------------------------- cuisine stats
cu = rest.dropna(subset=["cuisines"]).copy()
cu["cuisines"] = cu["cuisines"].str.strip()
cu = cu.assign(cuisine=cu["cuisines"].str.split(",")).explode("cuisine")
cu["cuisine"] = cu["cuisine"].str.strip()
cuisine_stats = cu.groupby("cuisine").agg(
    restaurants=("name", "size"),
    avg_rating=("rating", "mean"),
    rated=("rating", "count"),
    median_cost=("cost_for_two", "median"),
    pct_online=("online_order", lambda s: (s == "Yes").mean() * 100),
).reset_index()
cuisine_stats.to_csv("data/cuisine_stats.csv", index=False)
print("cuisines:", len(cuisine_stats))

# ----------------------------------------------------------- price bands
band = rest.groupby("price_band", observed=False).agg(
    restaurants=("name", "size"),
    avg_rating=("rating", "mean"),
    rated=("rating", "count"),
    pct_online=("online_order", lambda s: (s == "Yes").mean() * 100),
    median_votes=("votes", "median"),
).reset_index()
print("\nprice bands:\n", band.round(2))
band.to_csv("data/price_band_stats.csv", index=False)

# ------------------------------------------------------------ KPI summary
all_online = rest["online_order"].value_counts(normalize=True)["Yes"] * 100
summary = {
    "raw_rows": 51717,
    "raw_cols": 17,
    "full_rows": int(len(df)),
    "restaurants": int(len(rest)),
    "avg_rating": round(float(rest["rating"].mean()), 3),
    "pct_online": round(float(all_online), 1),
    "median_cost": float(rest["cost_for_two"].median()),
    "locations": int(area["location"].nunique()),
    "cuisines": int(cuisine_stats["cuisine"].nunique()),
}
print("\nKPIs:", summary)
with open("outputs/summary.json", "w") as f:
    json.dump(summary, f, indent=2)
