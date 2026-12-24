"""Build zomato_analysis.ipynb (cells only), then execute it with nbconvert.

Run:  python build_notebook.py
      jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=900 zomato_analysis.ipynb
"""
import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip("\n")))


def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip("\n")))


# ------------------------------------------------------------------ title
md("""
# Zomato Bangalore · Market Report

**Client question:** I am a first-time restaurant owner with a fixed budget, and I can open in **one** area of Bengaluru. Where should I open, what cuisine should I sell, what should I charge for two people, and does online delivery matter?

**Data:** [Zomato Bangalore Restaurants (Kaggle)](https://www.kaggle.com/datasets/himanshupoddar/zomato-bangalore-restaurants) — `zomato.csv`, 51,717 listing rows × 17 columns.

**Theme:** Zomato red (`#E23744`) and white. All charts are interactive Plotly charts: hover for values, and use the dropdown on the cuisine chart to switch views.

**Plan**

1. Load and inspect the file; choose the columns to keep.
2. Clean the rating (`"4.1/5"`, `"NEW"`, `"-"`) and the cost (`"1,200"`).
3. Split the full listing table from the restaurant table (one row per name + address).
4. Answer the four business questions, with a **"So the business should…"** line after each chart.
5. Pick one area, one cuisine and one price band for the client.

**Tables used from here on** (also saved to `data/` for the dashboard):

| Table | Grain | Used for |
|---|---|---|
| `df` → `data/zomato_full_clean.csv` | one row per restaurant × listing type | questions about listing types only |
| `rest` → `data/zomato_clean.csv` | one row per name + address | restaurant counts, ratings, cuisines, price bands |
""")

# ------------------------------------------------------------------ setup
md("""
## 0. Setup — Zomato red and white theme
""")
code(r'''
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from IPython.display import HTML, display

# Zomato theme: red and white
RED, RED_DARK, RED_SOFT, RED_LINE = "#E23744", "#B3131F", "#FDECEE", "#F6C9CD"
INK, MUTED, GRID, GREY = "#1C1C1C", "#6E6E6E", "#F3E1E3", "#9AA0A6"
PINK_SCALE = [[0, "#FFD9DD"], [0.45, "#F58C95"], [1, "#D92634"]]
FONT = dict(family='"Segoe UI", system-ui, Arial, sans-serif', size=13, color="#3A3A3A")
_plotly_inline_done = False


def red_shade(value, lo, hi):
    """Map a number to a hex colour on the Zomato pink-to-red scale."""
    t = float(np.clip((value - lo) / (hi - lo), 0, 1))
    stops = [(0.0, (255, 217, 221)), (0.45, (245, 140, 149)), (1.0, (217, 38, 52))]
    for (t0, c0), (t1, c1) in zip(stops[:-1], stops[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            r, g, b = [round(c0[i] + (c1[i] - c0[i]) * u) for i in range(3)]
            return f"#{r:02x}{g:02x}{b:02x}"
    return "#D92634"


def themed(fig, title, height=470):
    """Apply the Zomato red and white theme to a Plotly figure."""
    fig.update_layout(
        template="plotly_white",
        title=dict(text=title, font=dict(size=17, color=INK), x=0.01, xanchor="left"),
        font=FONT, height=height,
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        margin=dict(l=70, r=30, t=80, b=60),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=RED_LINE,
                        font=dict(family=FONT["family"], color=INK)),
        colorway=[RED, "#F58C95", RED_DARK, GREY],
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=RED_LINE, title_font=dict(size=12))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=RED_LINE, title_font=dict(size=12))
    return fig


def show(fig):
    """Show an interactive chart in the notebook (plotly.js inlined once)."""
    global _plotly_inline_done
    html = fig.to_html(full_html=False,
                       include_plotlyjs=("inline" if not _plotly_inline_done else False),
                       config={"displayModeBar": False})
    _plotly_inline_done = True
    display(HTML(html))
''')

# ------------------------------------------------------------------ step 1
md("""
## 1. Load and inspect

The raw file is **574 MB** because `reviews_list` and `menu_item` hold long text. A full load would take about 1.5 GB of memory, so the inspection walks the file in chunks and collects the shape, dtypes and null counts of all 17 columns.
""")
code(r'''
rows, dtypes, nulls = 0, None, None
for chunk in pd.read_csv("zomato.csv", chunksize=5000, low_memory=False):
    if dtypes is None:
        dtypes = chunk.dtypes.astype(str)
        nulls = chunk.isna().sum()
    else:
        nulls = nulls.add(chunk.isna().sum(), fill_value=0)
    rows += len(chunk)

inspection = pd.DataFrame({"dtype": dtypes, "nulls": nulls.astype(int)})
inspection["null_%"] = (inspection["nulls"] / rows * 100).round(1)
print(f"shape: ({rows}, {len(inspection)})")
inspection
''')
md("""
**Columns I keep:** `address`, `name`, `online_order`, `book_table`, `rate`, `votes`, `location`, `rest_type`, `cuisines`, `approx_cost(for two people)`, `listed_in(type)`, `listed_in(city)`.

**Columns I drop:**
- `url` — a link, no business value for this report.
- `phone` — contact data, not needed (1,208 missing).
- `reviews_list`, `menu_item` — long nested text, not needed for the four questions (they are most of the 574 MB).
- `dish_liked` — 54% missing and not needed for the four questions.

**Note on nulls:** `rate` has 7,775 missing values, which is why the rating count drops further after cleaning (`NEW` and `-` also become missing).
""")
code(r'''
USE = ["address", "name", "online_order", "book_table", "rate", "votes", "location",
       "rest_type", "cuisines", "approx_cost(for two people)", "listed_in(type)", "listed_in(city)"]
df = pd.read_csv("zomato.csv", usecols=USE)
print("loaded with usecols:", df.shape)
df.head(3)
''')

# ------------------------------------------------------------------ step 2
md("""
## 2. Clean the rating and the cost

- `rate` looks like `"4.1/5"`. `"NEW"` (new restaurant, no rating yet) and `"-"` (no rating) are turned into nulls, then `"/5"` is stripped and the column is converted to float, renamed to `rating`.
- `approx_cost(for two people)` has commas (`"1,200"`). Remove the commas, convert to a number, rename to `cost_for_two`.
""")
code(r'''
raw_rate = df["rate"].astype(str).str.strip()
print("values in rate that are not 'x.y/5':")
print(raw_rate[~raw_rate.str.contains("/5", na=False)].value_counts().to_string())

df["rating"] = pd.to_numeric(
    raw_rate.replace({"NEW": np.nan, "-": np.nan, "nan": np.nan}).str.replace("/5", "", regex=False),
    errors="coerce",
)
df["cost_for_two"] = pd.to_numeric(
    df["approx_cost(for two people)"].astype(str).str.replace(",", "", regex=False),
    errors="coerce",
)
df["votes"] = pd.to_numeric(df["votes"], errors="coerce")

df = df.drop(columns=["rate", "approx_cost(for two people)"]).rename(
    columns={"listed_in(type)": "listed_in_type", "listed_in(city)": "listed_in_city"}
)
print("missing ratings:", int(df["rating"].isna().sum()), "| missing cost:", int(df["cost_for_two"].isna().sum()))
print("rating range:", df["rating"].min(), "to", df["rating"].max())
df[["name", "online_order", "rating", "votes", "cost_for_two"]].head()
''')

# ------------------------------------------------------------------ step 3
md("""
## 3. Fix duplicates — full table vs restaurant table

The same restaurant appears again and again, once per `listed_in(type)` (Delivery, Dine-out, Buffet…). Two tables solve this:

- **Full table `df`** (51,717 rows): keeps listing types. Only for questions about listing types.
- **Restaurant table `rest`** (one row per **name + address**): used for all counts, ratings, cuisines and price bands.

The row count drops from 51,717 to 12,499 because the average restaurant has about 4 listing rows (one per type it appears in). This is not data loss: it removes the many-to-many duplication between restaurants and listing types.
""")
code(r'''
print("listing types in listed_in_type:", sorted(df["listed_in_type"].unique()))
print("rows in the full table:", len(df), "| exact duplicate rows:", int(df.duplicated().sum()))

# Example: one restaurant, several listing rows
display(df[df["name"] == "Jalsa"][["name", "address", "listed_in_type", "rating", "cost_for_two"]].head(8))

# Restaurant table: one row per name + address
rest = (df.sort_values(["name", "address", "listed_in_type"])
          .drop_duplicates(subset=["name", "address"], keep="first")
          .reset_index(drop=True))
per_restaurant = df.groupby(["name", "address"]).size()
print("rows in the full table:", len(df))
print("rows in the restaurant table (unique name + address):", len(rest))
print("rows per restaurant in the full table:", per_restaurant.describe()[["mean", "50%", "max"]].round(2).to_dict())

# Price bands on both tables (used below and by the dashboard)
bins, labels = [0, 300, 600, 1000, np.inf], ["Under 300", "300-600", "600-1000", "1000+"]
for frame in (df, rest):
    frame["price_band"] = pd.cut(frame["cost_for_two"], bins=bins, labels=labels, right=False)

import os
os.makedirs("data", exist_ok=True)
df.to_csv("data/zomato_full_clean.csv", index=False)
rest.to_csv("data/zomato_clean.csv", index=False)
print("saved data/zomato_full_clean.csv and data/zomato_clean.csv")
''')

# ------------------------------------------------------------------ Q1
md("""
## 4. Question 1 — Do restaurants that take online orders get better ratings and more votes?

Use the restaurant table (`rest`), so each restaurant counts once.
""")
code(r'''
online_vs_offline = (rest.groupby("online_order")
    .agg(restaurants=("name", "size"), avg_rating=("rating", "mean"), median_votes=("votes", "median"))
    .round(2))
display(online_vs_offline)

yes, no = online_vs_offline.loc["Yes"], online_vs_offline.loc["No"]
print(f"Average rating: {yes['avg_rating']:.2f} (online) vs {no['avg_rating']:.2f} (no online) = +{yes['avg_rating'] - no['avg_rating']:.2f}")
print(f"Median votes:   {yes['median_votes']:.0f} (online) vs {no['median_votes']:.0f} (no online) = {yes['median_votes'] / no['median_votes']:.1f}x")
print(f"Restaurants that take online orders: {(rest['online_order'] == 'Yes').mean() * 100:.1f}%")
''')
code(r'''
fig = go.Figure()
groups = [("Yes", "Takes online orders", RED, "rgba(226,55,68,0.18)"),
          ("No", "No online orders", GREY, "rgba(154,160,166,0.18)")]
for key, label, color, fill in groups:
    g = rest[rest["online_order"] == key]
    fig.add_trace(go.Box(
        x=[label] * len(g), y=g["rating"].dropna(), name=label,
        marker=dict(color=color, size=3), fillcolor=fill, line=dict(color=color, width=1.8),
        boxmean=True, boxpoints=False, width=0.45,
        hovertemplate="<b>" + label + "</b><br>%{y:.1f} stars<extra></extra>",
    ))
    row = online_vs_offline.loc[key]
    fig.add_annotation(
        x=label, y=1.03, xref="x", yref="paper", xanchor="center", yanchor="bottom", showarrow=False,
        text=f"<b>{row['avg_rating']:.2f}</b> avg rating · <b>{row['median_votes']:.0f}</b> median votes",
        font=dict(size=12, color=color if key == "Yes" else "#5F6368"),
    )
themed(fig, "Rating by online ordering (box plot)", height=470).update_layout(
    showlegend=False, yaxis_title="Rating (out of 5)", yaxis_range=[2.4, 5.05], margin=dict(t=90)
)
show(fig)
''')
md("""
**So the business should…** take online orders. Restaurants that take online orders average **3.65** stars against **3.59** for those that do not, and their median vote count is **52 against 8** (6.6 times more). The rating gap is small; the visibility gap is large.

*Caution:* this is a correlation, not proof that online ordering causes better ratings. Restaurants that already get more footfall open online ordering, and higher-priced or better-run restaurants are more likely to do both. See the interview notes in `README.md`.
""")

# ------------------------------------------------------------------ Q2
md("""
## 5. Question 2 — Which areas are crowded, and which are under-served?

Per `location` on the restaurant table: number of restaurants, average rating, median cost, share that take online orders, median votes.
""")
code(r'''
area = (rest.dropna(subset=["location"])
    .groupby("location")
    .agg(restaurants=("name", "size"), avg_rating=("rating", "mean"), rated=("rating", "count"),
         median_cost=("cost_for_two", "median"),
         pct_online=("online_order", lambda s: (s == "Yes").mean() * 100),
         median_votes=("votes", "median"))
    .reset_index())
cols = ["location", "restaurants", "avg_rating", "median_cost", "pct_online", "median_votes"]
print("areas:", len(area), "| city avg rating:", round(rest["rating"].mean(), 2))

print("\nHighest average rating among areas with 100+ restaurants:")
display(area[area["restaurants"] >= 100].sort_values("avg_rating", ascending=False)[cols].round(2).head(10))

print("Most crowded areas:")
display(area.sort_values("restaurants", ascending=False)[cols].round(2).head(6))

print("Lowest average rating among areas with 100+ restaurants:")
display(area[area["restaurants"] >= 100].sort_values("avg_rating")[cols].round(2).head(6))
''')
code(r'''
# Scatter: count on x, average rating on y. Bubble size = median cost for two.
# Top-left shaded zone = fewer restaurants than the median area, rating above the city average.
pts = area[(area["restaurants"] >= 30) & area["avg_rating"].notna()].copy()
city_avg = rest["rating"].mean()
ref_count = pts["restaurants"].median()
xmin, xmax = pts["restaurants"].min() * 0.85, pts["restaurants"].max() * 1.35
ymin, ymax = pts["avg_rating"].min() - 0.06, pts["avg_rating"].max() + 0.08
lx = lambda v: (np.log10(v) - np.log10(xmin)) / (np.log10(xmax) - np.log10(xmin))
py = lambda v: (v - ymin) / (ymax - ymin)

size = 8 + 32 * np.sqrt(pts["median_cost"].fillna(300) / pts["median_cost"].max())
fig = go.Figure(go.Scatter(
    x=pts["restaurants"], y=pts["avg_rating"], mode="markers", text=pts["location"],
    customdata=np.stack([pts["median_cost"], pts["pct_online"].round(1), pts["median_votes"], pts["rated"]], axis=-1),
    marker=dict(size=size, color=pts["avg_rating"], colorscale=PINK_SCALE,
                cmin=pts["avg_rating"].min() - 0.05, cmax=pts["avg_rating"].max() + 0.02,
                colorbar=dict(title=dict(text="Avg rating", side="right"), thickness=10, len=0.7, outlinewidth=0),
                line=dict(color="white", width=1.5), opacity=0.92),
    hovertemplate="<b>%{text}</b><br>Restaurants: %{x}<br>Avg rating: %{y:.2f}<br>"
                  "Median cost for two: ₹%{customdata[0]:,.0f}<br>Online orders: %{customdata[1]}%<br>"
                  "Median votes: %{customdata[2]:,.0f}<extra></extra>",
))
# Quadrant lines + shaded opportunity zone
fig.add_shape(type="rect", xref="x", yref="y", x0=xmin, x1=ref_count, y0=city_avg, y1=ymax,
              fillcolor="rgba(226,55,68,0.07)", line_width=0, layer="below")
fig.add_shape(type="line", xref="x", yref="y", x0=ref_count, x1=ref_count, y0=ymin, y1=ymax,
              line=dict(color="#E9A3AA", width=1, dash="dot"))
fig.add_shape(type="line", xref="x", yref="y", x0=xmin, x1=xmax, y0=city_avg, y1=city_avg,
              line=dict(color="#E9A3AA", width=1, dash="dot"))
# Callouts use paper coordinates (data-referenced annotation text on a log axis with an
# explicit range renders empty in the bundled Plotly build).
pick = area[area["location"] == "Koramangala 5th Block"].iloc[0]
fig.add_annotation(xref="paper", yref="paper", x=0.012, y=0.985, text="OPPORTUNITY ZONE",
                   showarrow=False, xanchor="left", yanchor="top", font=dict(size=11, color=RED_DARK))
fig.add_annotation(xref="paper", yref="paper", x=lx(pick["restaurants"]), y=py(pick["avg_rating"]),
                   ax=30, ay=42, text="★ Our pick: Koramangala 5th Block", showarrow=True, arrowhead=0,
                   arrowcolor=RED_DARK, arrowwidth=1.5, font=dict(size=12, color=RED_DARK),
                   bgcolor=RED_SOFT, bordercolor=RED_LINE, borderpad=4)

themed(fig, "Areas: restaurant count vs average rating (bubble size = median cost for two)")
fig.update_layout(
    xaxis=dict(type="log", title="Number of restaurants (log scale)",
               tickvals=[30, 50, 100, 200, 500, 1000], ticktext=["30", "50", "100", "200", "500", "1,000"],
               range=[np.log10(xmin), np.log10(xmax)]),
    yaxis=dict(title="Average rating (out of 5)", range=[ymin, ymax]),
    margin=dict(l=70, r=30, t=85, b=60),
)
show(fig)
''')
md("""
**So the business should…** open in **Koramangala 5th Block**. It has **267** restaurants (Indiranagar 532, Whitefield 885), the **highest average rating of any area with 100+ restaurants (3.91 against 3.63 citywide)**, 61% of outlets take online orders, and the median outlet has 128 votes. Lavelle Road rates higher (4.07) but only has 56 restaurants, a median cost for two of ₹1,200 and 32% online — that is a premium market, not a fixed-budget one. The most crowded areas (Whitefield 885, Electronic City 730, BTM 728) rate at or below the city average (3.60, 3.47, 3.56).
""")

# ------------------------------------------------------------------ Q3
md("""
## 6. Question 3 — Which cuisines are oversupplied, and which are rare but highly rated?

`cuisines` holds a comma list (`"North Indian, Chinese"`). Split on `,` and `explode()` so each cuisine gets its own row, then count restaurants and average rating per cuisine (restaurant table).
""")
code(r'''
cu = rest.dropna(subset=["cuisines"]).copy()
cu["cuisine"] = cu["cuisines"].str.strip().str.split(",")
cu = cu.explode("cuisine")
cu["cuisine"] = cu["cuisine"].str.strip().str.title()
cuisine_stats = (cu.groupby("cuisine")
    .agg(restaurants=("name", "size"), avg_rating=("rating", "mean"), rated=("rating", "count"),
         median_cost=("cost_for_two", "median"),
         pct_online=("online_order", lambda s: (s == "Yes").mean() * 100))
    .round(2).reset_index())
print("cuisines:", len(cuisine_stats), "| rows after explode:", len(cu))

print("\nMost common cuisines (oversupply check):")
display(cuisine_stats.sort_values("restaurants", ascending=False).head(10))

print("Rare but highly rated (20-100 outlets, 15+ rated):")
display(cuisine_stats[cuisine_stats["restaurants"].between(20, 100) & (cuisine_stats["rated"] >= 15)]
        .sort_values("avg_rating", ascending=False).head(10))

print("Mid-priced cuisines with 150+ outlets, sorted by average rating:")
display(cuisine_stats[(cuisine_stats["restaurants"] >= 150) & (cuisine_stats["median_cost"] <= 1000)]
        .sort_values("avg_rating", ascending=False).head(10))
''')
code(r'''
common = cuisine_stats.sort_values("restaurants", ascending=False).head(15).iloc[::-1]
rated = (cuisine_stats[(cuisine_stats["rated"] >= 20) & (cuisine_stats["restaurants"] >= 20)]
         .sort_values("avg_rating", ascending=False).head(15).iloc[::-1])


def cuisine_bar(frame, name, visible):
    return go.Bar(
        x=frame["restaurants"], y=frame["cuisine"], orientation="h", name=name, visible=visible,
        marker=dict(color=[red_shade(v, 3.4, 4.3) for v in frame["avg_rating"]],
                    line=dict(color="white", width=1)),
        text=[f"{v:.2f} ★" for v in frame["avg_rating"]], textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=RED_DARK),
        customdata=np.stack([frame["avg_rating"], frame["rated"], frame["median_cost"]], axis=-1),
        hovertemplate="<b>%{y}</b><br>Outlets: %{x}<br>Avg rating: %{customdata[0]:.2f}<br>"
                      "Rated outlets: %{customdata[1]:.0f}<br>Median cost for two: ₹%{customdata[2]:,.0f}<extra></extra>",
    )


fig = go.Figure([cuisine_bar(common, "Most common", True),
                 cuisine_bar(rated, "Highest rated", False)])
themed(fig, "Cuisines: supply (bar length) and quality (colour + label)", height=560)
fig.update_layout(
    showlegend=False, margin=dict(l=130, r=70, t=100, b=60), xaxis_title="Number of restaurants",
    updatemenus=[dict(
        type="dropdown", x=1.0, xanchor="right", y=1.15, yanchor="top", showactive=True,
        bgcolor=RED_SOFT, bordercolor=RED_LINE, font=dict(color=RED_DARK, size=12),
        buttons=[
            dict(label="Most common", method="update",
                 args=[{"visible": [True, False]}, {"xaxis.title.text": "Number of restaurants"}]),
            dict(label="Highest rated", method="update",
                 args=[{"visible": [False, True]},
                       {"xaxis.title.text": "Number of restaurants (sorted by average rating)"}]),
        ],
    )],
)
show(fig)
''')
md("""
**So the business should…** avoid the oversupplied cuisines and pick one with an above-city rating and a mid ticket. North Indian (5,036 outlets, 3.57), Chinese (3,589, 3.54), South Indian (2,380, 3.57), Fast Food (2,124, 3.56) and Biryani (1,752, 3.51) are crowded and rate at or below the 3.63 city average. **Italian** has 552 outlets, a 3.88 average rating, a median cost of ₹700 for two and 61% online. European (4.16), Asian (4.09), Mediterranean (4.20) and Japanese (4.22) rate higher but cost ₹1,200–1,575 for two — a bigger budget than the client has.
""")

# ------------------------------------------------------------------ Q4
md("""
## 7. Question 4 — Which price range for two people gets the best ratings?

Cut `cost_for_two` into bands: under 300, 300–600, 600–1000, 1000+.
""")
code(r'''
bands = (rest.groupby("price_band", observed=False)
    .agg(restaurants=("name", "size"), avg_rating=("rating", "mean"), rated=("rating", "count"),
         pct_online=("online_order", lambda s: (s == "Yes").mean() * 100),
         median_votes=("votes", "median"))
    .round(2))
display(bands)
print("share of restaurants with no rating, by band (%):")
print(rest.groupby("price_band", observed=False)["rating"].apply(lambda s: round(s.isna().mean() * 100, 1)).to_string())
''')
md("""
The `1000+` band rates highest (4.03) but only 35% of those outlets take online orders and the ticket needs a premium budget. Among the bands a fixed-budget kitchen can enter, `600-1000` is the best.
""")
code(r'''
order = ["Under 300", "300-600", "600-1000", "1000+"]
b = bands.reindex(order)
pick_band = "600-1000"
colors = [RED if band == pick_band else "#FFC4CA" for band in order]
city_avg = rest["rating"].mean()

fig = go.Figure(go.Bar(
    x=order, y=b["avg_rating"],
    marker=dict(color=colors, line=dict(color="white", width=1.5)),
    text=[f"{v:.2f}" for v in b["avg_rating"]], textposition="outside", cliponaxis=False,
    textfont=dict(size=12, color=RED_DARK),
    customdata=np.stack([b["restaurants"], b["pct_online"], b["median_votes"]], axis=-1),
    hovertemplate="<b>₹%{x} for two</b><br>Avg rating: %{y:.2f}<br>Restaurants: %{customdata[0]:,.0f}<br>"
                  "Online orders: %{customdata[1]:.1f}%<br>Median votes: %{customdata[2]:,.0f}<extra></extra>",
))
themed(fig, "Price band for two vs average rating (red bar = our pick)", height=460)
fig.update_layout(
    showlegend=False, margin=dict(l=70, r=30, t=85, b=60),
    xaxis=dict(type="category", categoryorder="array", categoryarray=order, tickvals=order,
               ticktext=["Under 300", "300-600", "<b>600-1000 ★</b>", "1000+"]),
    yaxis=dict(title="Average rating", range=[3.0, 4.35]),
    shapes=[dict(type="line", xref="paper", x0=0, x1=1, yref="y", y0=city_avg, y1=city_avg,
                 line=dict(color="#9A6B70", width=1.2, dash="dash"))],
    annotations=[dict(xref="paper", x=1, y=city_avg, yref="y", text=f"city avg {city_avg:.2f}",
                      showarrow=False, xanchor="right", yanchor="bottom",
                      font=dict(size=10, color="#7A565A"))],
)
show(fig)
''')
md("""
**So the business should…** price **₹600–1000 for two**. That band averages **3.66** stars (against 3.55 for both cheaper bands), has the **highest online share (66%)** and a median of **93 votes** (against 20 in ₹300–600 and 8 under ₹300). The ₹1,000+ band averages 4.03 but only 35% of those outlets take online orders, and the ticket is double.
""")

# ------------------------------------------------------------------ recommendation
md("""
## 8. Recommendation — one area, one cuisine, one price band

**Open an Italian restaurant in Koramangala 5th Block, priced at ₹600–1000 for two (median Italian ticket there: ₹750).**

- **Area — Koramangala 5th Block:** 267 restaurants vs 532 in Indiranagar and 885 in Whitefield. Average rating **3.91 against 3.63 citywide** — the best of any area with 100+ restaurants. 61% take online orders; median outlet has 128 votes.
- **Cuisine — Italian:** 552 outlets citywide (one ninth of North Indian's 5,036), average **3.88**, median cost ₹700, 61% online. In Koramangala 5th Block, **20 Italian outlets average 4.03**.
- **Price — ₹600–1000 for two:** the band averages 3.66 citywide (3.55 below ₹600), takes 66% online orders and has 93 median votes. In Koramangala 5th Block the band averages **3.96**; the **11 Italian outlets in that band average 4.15**.
- **Online delivery — yes:** online-order restaurants average 3.65 vs 3.59 and have a **6.6× higher median vote count** (52 vs 8). The band with the highest online share (600–1000, 66%) is also the recommended one.

The numbers below check this combination directly in the restaurant table.
""")
code(r'''
loc_name, cuisine_name, band_name = "Koramangala 5th Block", "Italian", "600-1000"
loc_row = area.set_index("location").loc[loc_name]
it_all = cuisine_stats.set_index("cuisine").loc[cuisine_name]
it_loc = cu[(cu["location"] == loc_name) & (cu["cuisine"] == cuisine_name)]
it_loc_band = it_loc[it_loc["price_band"] == band_name]
it_city_band = cu[(cu["cuisine"] == cuisine_name) & (cu["price_band"] == band_name)]

print(f"AREA      {loc_name}: {loc_row['restaurants']} restaurants, avg rating {loc_row['avg_rating']:.2f} "
      f"(city {rest['rating'].mean():.2f}), median cost Rs {loc_row['median_cost']:.0f}, "
      f"{loc_row['pct_online']:.1f}% online, median votes {loc_row['median_votes']:.0f}")
print(f"CUISINE   {cuisine_name}: {it_all['restaurants']:.0f} outlets citywide, avg rating {it_all['avg_rating']:.2f}, "
      f"median cost Rs {it_all['median_cost']:.0f}, {it_all['pct_online']:.1f}% online")
print(f"          in {loc_name}: {len(it_loc)} outlets, avg rating {it_loc['rating'].mean():.2f}, "
      f"median cost Rs {it_loc['cost_for_two'].median():.0f}")
print(f"BAND      Rs {band_name}: citywide avg rating {bands.loc[band_name, 'avg_rating']:.2f}, "
      f"{bands.loc[band_name, 'pct_online']:.1f}% online, median votes {bands.loc[band_name, 'median_votes']:.0f}")
print(f"COMBO     {cuisine_name} in {loc_name} at Rs {band_name}: {len(it_loc_band)} outlets, "
      f"avg rating {it_loc_band['rating'].mean():.2f}")
print(f"          {cuisine_name} citywide at Rs {band_name}: {len(it_city_band)} outlets, "
      f"avg rating {it_city_band['rating'].mean():.2f}, {it_city_band['online_order'].eq('Yes').mean() * 100:.1f}% online, "
      f"median votes {it_city_band['votes'].median():.0f}")
it_loc_band.sort_values("rating", ascending=False)[["name", "rating", "votes", "cost_for_two", "online_order"]].head(8)
''')
md("""
### Stress-test note

The pick was re-run with a second dedupe rule (prefer a rated row per name + address) and with rating minimums of 10, 25, 50 and 100 votes (`stress_test.py`; results in `outputs/stress_test.json`). Koramangala 5th Block stays the top area with 100+ rated outlets in all 10 scenarios (3.91–4.18). ₹600–1000 stays the best non-premium band up to a 25-vote minimum. The combo stays at 11 outlets averaging 4.15 (4.33–4.34 at a 50-vote minimum).

The cuisine pick is the weakest link. Citywide in the ₹600–1000 band (30+ rated outlets), **American** (4.03, 73 outlets) and **Burger** (4.00, 94 outlets) rate higher than **Italian** (3.83, 229 outlets). Italian stays the pick because it has the deepest sample in Koramangala 5th Block at this price (11 outlets, 4.15). **American or Burger are the higher-rated alternatives if rating comes first.** The other area and price caveats are in `README.md` → Stress test.
""")
md("""
## 9. Deliverables

- `dashboard/index.html` — one-page interactive dashboard in Zomato red and white: 4 KPI cards, area opportunity map (click a bubble to filter), cuisine bars (toggle Most common / Highest rated), price-band bars, online-order box plot and a location filter. Open it in any browser; it works offline.
- `dashboard/dashboard.png` — screenshot for the README.
- `data/zomato_clean.csv`, `data/zomato_full_clean.csv`, `data/area_stats.csv`, `data/cuisine_stats.csv`, `data/price_band_stats.csv` — cleaned tables, ready to import into Power BI or Tableau.
- `README.md` — client question, 3-bullet recommendation, screenshot and interview answers.
""")

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
}
with open("zomato_analysis.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("wrote zomato_analysis.ipynb with", len(cells), "cells")
