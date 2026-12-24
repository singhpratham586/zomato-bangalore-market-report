"""Stress-test the recommendation (Koramangala 5th Block, Italian, 600-1000 for two).

Variants:
  dedupe : D0 = first row per name+address sorted by listed_in_type (current rule)
           D1 = prefer a rated row, then the row with most votes, per name+address
  votes  : a rating counts only if the restaurant has at least K votes (0, 10, 25, 50, 100)
  outlets: ranking gates on number of rated outlets (area 50/100/150, cuisine 30/50/100)

Writes outputs/stress_test.json and prints the checks.
"""
import json
import os

import numpy as np
import pandas as pd

USE = ["address", "name", "online_order", "book_table", "rate", "votes", "location",
       "rest_type", "cuisines", "approx_cost(for two people)", "listed_in(type)", "listed_in(city)"]
BANDS = ["Under 300", "300-600", "600-1000", "1000+"]
PICK_AREA, PICK_CUISINE, PICK_BAND = "Koramangala 5th Block", "Italian", "600-1000"

raw = pd.read_csv("zomato.csv", usecols=USE)
raw["rating"] = pd.to_numeric(
    raw["rate"].astype(str).str.strip().replace({"NEW": np.nan, "-": np.nan, "nan": np.nan})
    .str.replace("/5", "", regex=False), errors="coerce")
raw["cost_for_two"] = pd.to_numeric(
    raw["approx_cost(for two people)"].astype(str).str.replace(",", "", regex=False), errors="coerce")
raw = raw.drop(columns=["rate", "approx_cost(for two people)"]).rename(
    columns={"listed_in(type)": "listed_in_type", "listed_in(city)": "listed_in_city"})
raw["price_band"] = pd.cut(raw["cost_for_two"], bins=[0, 300, 600, 1000, np.inf], labels=BANDS, right=False)

# ------------------------------------------------------------ dedupe rules
d0 = (raw.sort_values(["name", "address", "listed_in_type"])
         .drop_duplicates(subset=["name", "address"], keep="first").reset_index(drop=True))

tmp = raw.assign(_rated=raw["rating"].notna().astype(int), _votes=raw["votes"].fillna(-1))
d1 = (tmp.sort_values(["name", "address", "_rated", "_votes", "listed_in_type"],
                      ascending=[True, True, False, False, True])
         .drop_duplicates(subset=["name", "address"], keep="first")
         .drop(columns=["_rated", "_votes"]).reset_index(drop=True))

# what changed between the two restaurant tables
key = ["name", "address"]
m = d0[key + ["rating", "votes", "cost_for_two"]].merge(
    d1[key + ["rating", "votes", "cost_for_two"]], on=key, suffixes=("_d0", "_d1"))
print("=== DEDUPE DIFF ===")
print("restaurants:", len(d0), len(d1))
print("rows with a different rating value:", int((m["rating_d0"].fillna(-1) != m["rating_d1"].fillna(-1)).sum()))
print("unrated in D0 but rated in D1:", int((m["rating_d0"].isna() & m["rating_d1"].notna()).sum()))
print("rated in D0 but unrated in D1:", int((m["rating_d0"].notna() & m["rating_d1"].isna()).sum()))
print("rows with a different cost:", int((m["cost_for_two_d0"] != m["cost_for_two_d1"]).sum()))
for name, frame in [("D0", d0), ("D1", d1)]:
    print(f"{name}: rated {int(frame['rating'].notna().sum())}, avg rating {frame['rating'].mean():.3f}, "
          f"pct online {(frame['online_order'] == 'Yes').mean() * 100:.1f}, median cost {frame['cost_for_two'].median():.0f}")


# ------------------------------------------------------------ helpers
def evaluate(rest, min_votes, tag):
    r = rest.copy()
    r["rating"] = r["rating"].where(r["votes"] >= min_votes)
    city_avg = r["rating"].mean()

    area = (r.dropna(subset=["location"]).groupby("location")
            .agg(n=("name", "size"), rated=("rating", "count"), avg=("rating", "mean"),
                 cost=("cost_for_two", "median"), pct_online=("online_order", lambda s: (s == "Yes").mean() * 100))
            .reset_index())
    k5b = area.set_index("location").loc[PICK_AREA]

    def area_rank(min_rated):
        g = area[area["rated"] >= min_rated].sort_values("avg", ascending=False).reset_index(drop=True)
        rank = int(g.index[g["location"] == PICK_AREA][0]) + 1 if (g["location"] == PICK_AREA).any() else None
        return rank, len(g), g.head(3)

    cu = r.dropna(subset=["cuisines"]).copy()
    cu["cuisine"] = cu["cuisines"].str.strip().str.split(",")
    cu = cu.explode("cuisine")
    cu["cuisine"] = cu["cuisine"].str.strip().str.title()
    cs = (cu.groupby("cuisine")
          .agg(n=("name", "size"), rated=("rating", "count"), avg=("rating", "mean"),
               cost=("cost_for_two", "median"),
               pct_online=("online_order", lambda s: (s == "Yes").mean() * 100)).reset_index())
    it = cs.set_index("cuisine").loc[PICK_CUISINE]

    def cuisine_rank(frame, min_rated):
        g = frame[frame["rated"] >= min_rated].sort_values("avg", ascending=False).reset_index(drop=True)
        rank = int(g.index[g["cuisine"] == PICK_CUISINE][0]) + 1 if (g["cuisine"] == PICK_CUISINE).any() else None
        return rank, len(g), g.head(5)

    aff = cs[cs["cost"] <= 1000]
    it_rank50, it_n50, it_top = cuisine_rank(cs, 50)
    it_rank100, _, _ = cuisine_rank(cs, 100)
    aff_rank50, aff_n50, aff_top = cuisine_rank(aff, 50)
    aff_rank100, _, _ = cuisine_rank(aff, 100)

    # price bands
    band = (r.groupby("price_band", observed=False)
            .agg(n=("name", "size"), rated=("rating", "count"), avg=("rating", "mean"),
                 pct_online=("online_order", lambda s: (s == "Yes").mean() * 100),
                 votes=("votes", "median")))
    non_premium_best = band.drop(index="1000+", errors="ignore")["avg"].idxmax()

    # cuisines inside the recommended band
    in_band = cu[cu["price_band"] == PICK_BAND]
    ib = (in_band.groupby("cuisine")
          .agg(n=("name", "size"), rated=("rating", "count"), avg=("rating", "mean"),
               cost=("cost_for_two", "median")).reset_index())
    ib_rank, ib_n, ib_top = cuisine_rank(ib, 30)
    ib_it = ib.set_index("cuisine").loc[PICK_CUISINE] if PICK_CUISINE in set(ib["cuisine"]) else None

    # the exact combo
    combo = cu[(cu["location"] == PICK_AREA) & (cu["cuisine"] == PICK_CUISINE)]
    combo_band = combo[combo["price_band"] == PICK_BAND]
    it_area = combo

    ar50, ar50_n, _ = area_rank(50)
    ar100, ar100_n, area_top100 = area_rank(100)
    ar150, ar150_n, _ = area_rank(150)

    row = {
        "scenario": tag, "min_votes": min_votes,
        "rated_restaurants": int(r["rating"].notna().sum()),
        "city_avg": round(city_avg, 3),
        # area
        "k5b_n": int(k5b["n"]), "k5b_rated": int(k5b["rated"]), "k5b_avg": round(k5b["avg"], 2),
        "k5b_rank_rated50": ar50, "k5b_rank_rated100": ar100, "k5b_rank_rated150": ar150,
        "areas_rated100": ar100_n,
        "top_area_rated100": f'{area_top100.iloc[0]["location"]} ({area_top100.iloc[0]["avg"]:.2f})',
        # cuisine
        "italian_n": int(it["n"]), "italian_rated": int(it["rated"]), "italian_avg": round(it["avg"], 2),
        "italian_cost": float(it["cost"]), "italian_rank_rated50": it_rank50, "italian_rank_rated100": it_rank100,
        "aff_n50": aff_n50, "aff_rank50": aff_rank50, "aff_rank100": aff_rank100,
        "top_aff_rated50": "; ".join(f'{x.cuisine} {x.avg:.2f}' for x in aff_top.itertuples()),
        # band
        "band_avg": {b: (None if pd.isna(band.loc[b, "avg"]) else round(float(band.loc[b, "avg"]), 2)) for b in BANDS},
        "band_online": {b: round(float(band.loc[b, "pct_online"]), 1) for b in BANDS},
        "non_premium_best_band": non_premium_best,
        # in-band cuisine
        "italian_in_band": None if ib_it is None else {"n": int(ib_it["n"]), "avg": round(ib_it["avg"], 2)},
        "italian_in_band_rank30": ib_rank, "in_band_cuisines_rated30": ib_n,
        "top_in_band_rated30": "; ".join(f'{x.cuisine} {x.avg:.2f} (n={int(x.n)})' for x in ib_top.itertuples()),
        # combo
        "k5b_italian": {"n": int(len(it_area)), "avg": None if it_area["rating"].notna().sum() == 0 else round(float(it_area["rating"].mean()), 2)},
        "combo_n": int(len(combo_band)),
        "combo_avg": None if combo_band["rating"].notna().sum() == 0 else round(float(combo_band["rating"].mean()), 2),
    }
    return row, area, cs, band, ib


scenarios = []
for dedupe_name, table in [("D0 current", d0), ("D1 prefer-rated", d1)]:
    for k in [0, 10, 25, 50, 100]:
        row, area, cs, band, ib = evaluate(table, k, f"{dedupe_name} | votes>={k}")
        scenarios.append(row)

# extra: minimum rated outlets for area ranking (D0 and D1, votes>=0), thresholds 200/250
extra = {}
for dedupe_name, table in [("D0", d0), ("D1", d1)]:
    r = table.copy()
    area = (r.dropna(subset=["location"]).groupby("location")
            .agg(n=("name", "size"), rated=("rating", "count"), avg=("rating", "mean")).reset_index())
    out = {}
    for T in [150, 200, 250]:
        g = area[area["rated"] >= T].sort_values("avg", ascending=False).reset_index(drop=True)
        out[f"rated>={T}"] = {
            "areas": len(g),
            "k5b_rank": int(g.index[g["location"] == PICK_AREA][0]) + 1 if (g["location"] == PICK_AREA).any() else None,
            "top5": [(x.location, round(x.avg, 2), int(x.rated)) for x in g.head(5).itertuples()],
        }
    extra[dedupe_name] = out

# ------------------------------------------------------------ print
print("\n=== SCENARIOS ===")
cols = ["scenario", "rated_restaurants", "city_avg", "k5b_n", "k5b_avg", "k5b_rank_rated100",
        "italian_avg", "italian_rank_rated50", "aff_rank50", "non_premium_best_band",
        "italian_in_band_rank30", "combo_n", "combo_avg"]
pd.set_option("display.width", 250)
print(pd.DataFrame(scenarios)[cols].to_string(index=False))

for row in scenarios:
    print("\n--", row["scenario"])
    print("  area: K5B rated", row["k5b_rated"], "| rank among areas with >=50/100/150 rated:",
          row["k5b_rank_rated50"], row["k5b_rank_rated100"], row["k5b_rank_rated150"],
          "| top area (100+ rated):", row["top_area_rated100"])
    print("  cuisine: Italian avg", row["italian_avg"], "rank 50+ rated:", row["italian_rank_rated50"],
          "/", row["aff_n50"], "affordable | rank affordable:", row["aff_rank50"])
    print("  affordable top:", row["top_aff_rated50"])
    print("  band avg:", row["band_avg"], "| online %:", row["band_online"], "| best non-premium:", row["non_premium_best_band"])
    print("  in-band 600-1000: Italian", row["italian_in_band"], "rank(30+ rated):", row["italian_in_band_rank30"],
          "of", row["in_band_cuisines_rated30"])
    print("  in-band top:", row["top_in_band_rated30"])
    print("  combo K5B+Italian:", row["k5b_italian"], "| in 600-1000:", row["combo_n"], "outlets,", row["combo_avg"])

print("\n=== AREA GATE BY RATED OUTLETS ===")
for dname, d in extra.items():
    for gate, info in d.items():
        print(dname, gate, "areas:", info["areas"], "| K5B rank:", info["k5b_rank"], "| top5:", info["top5"])

os.makedirs("outputs", exist_ok=True)
with open("outputs/stress_test.json", "w") as f:
    json.dump({"scenarios": scenarios, "area_gate": extra}, f, indent=2, default=str)
print("\nsaved outputs/stress_test.json")
