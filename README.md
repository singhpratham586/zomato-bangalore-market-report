# Zomato Bangalore — Food Delivery & Restaurant Analytics

**Project 1 · Market report for a new restaurant or cloud kitchen in Bengaluru**

## The client's question

> I am a first-time restaurant owner with a fixed budget, and I can open in **one** area of Bengaluru. Where should I open, what cuisine should I sell, what should I charge for two people, and does online delivery matter?

**Data:** Zomato Bangalore Restaurants (Kaggle) — `zomato.csv`, **51,717 rows × 17 columns** (574 MB). The raw file is not in git; the cleaned extracts are in `data/`.

**Theme:** Zomato red (`#E23744`) and white, in the notebook and the dashboard. All charts are interactive.

---

## Final recommendation

> **Open an Italian restaurant in Koramangala 5th Block, priced at ₹600–1000 for two, and take online orders.**

- **Area — Koramangala 5th Block.** 267 restaurants (Indiranagar has 532, Whitefield 885) and the **highest average rating of any area with 100+ restaurants: 3.91 against 3.63 citywide**. 61% of outlets take online orders, the median outlet has 128 votes, and the median cost for two is ₹500. It is rated well without being the most crowded.
- **Cuisine — Italian.** 552 outlets citywide (one ninth of North Indian's 5,036), **average rating 3.88**, median cost ₹700 for two, 61% online. In Koramangala 5th Block, **20 Italian outlets average 4.03**. The crowded cuisines rate below the city average: North Indian 3.57 (5,036 outlets), Chinese 3.54 (3,589), Biryani 3.51 (1,752).
- **Price — ₹600–1000 for two, with online delivery.** This band averages **3.66** stars (against 3.55 below ₹600), has the **highest online share (66%)** and **93 median votes** (against 20 in ₹300–600). In Koramangala 5th Block the band averages 3.96, and the 11 Italian outlets in that band there average **4.15**. Online-order restaurants average 3.65 vs 3.59 and have **6.6× the median votes** (52 vs 8).

The ₹1,000+ band rates higher (4.03) but only 35% of those outlets take online orders and the ticket needs a premium budget. The rare, highly rated cuisines (European 4.16, Asian 4.09, Mediterranean 4.20, Japanese 4.22) cost ₹1,200–1,575 for two — a larger budget than the client has.

---

## Dashboard

![Zomato Bangalore market report dashboard](dashboard/dashboard.png)

**Public link (GitHub Pages):** https://singhpratham586.github.io/zomato-bangalore-market-report/

**Offline:** open `dashboard/index.html` in any browser. It is one self-contained page (works offline, about 4.8 MB) with:

| Element | What it does |
|---|---|
| Location filter (dropdown) | Re-slices the KPI cards and all four charts by area. "Reset to all Bengaluru" clears it. |
| 4 KPI cards | Restaurants, average rating, % that take online orders, median cost for two, each compared with the city. |
| Area opportunity map | Interactive scatter: outlet count (log scale) vs average rating, bubble size = median cost. Shaded top-left = opportunity zone. **Click a bubble to filter the page.** |
| Cuisine bars | Bar = number of outlets, colour and label = average rating. Toggle **Most common / Highest rated**. |
| Price-band bars | Average rating by cost for two; red bar = recommended band. Toggle **Avg rating / Outlet count**. |
| Online-order box plot | Rating distribution for online vs offline, with average rating and median votes above each box. Hover for quartiles. |

URL option: `dashboard/index.html?area=Koramangala%205th%20Block` opens the page already filtered to that area.

**Power BI / Tableau note:** neither Power BI Desktop nor Tableau is installed on this machine, so the dashboard above is a self-contained interactive HTML page built with Plotly in the same red-and-white theme, with every element the brief asked for. The cleaned tables are ready for Power BI Desktop if you want the `.pbix`: `Get Data → Text/CSV → data/zomato_clean.csv` (one row per restaurant, includes `price_band`, `rating`, `cost_for_two`, `online_order`, `location`, `cuisines`). KPI cards = Card visuals; area scatter = Scatter chart (count on X, avg rating on Y, `location` as legend/details); cuisine and price-band bars = Clustered bar/column charts; location filter = Slicer on `location`. `data/area_stats.csv`, `data/cuisine_stats.csv` and `data/price_band_stats.csv` hold the pre-aggregated numbers.

---

## What the data says

| Business question | Answer | Key numbers |
|---|---|---|
| Do online-order restaurants rate and get voted better? | Yes, on both counts — mostly on votes | Avg rating **3.65 vs 3.59**; median votes **52 vs 8** (6.6×); 6,602 vs 5,897 restaurants; 52.8% take online orders |
| Which areas are crowded / under-served? | Crowded: Whitefield, Electronic City, BTM, HSR, Marathahalli, Indiranagar. Opportunity: Koramangala 5th Block, Koramangala 4th Block, Indiranagar, Jayanagar, Kalyan Nagar | Whitefield 885 outlets @ 3.60; Electronic City 730 @ 3.47; BTM 728 @ 3.56. Koramangala 5th Block 267 @ **3.91**; Indiranagar 532 @ 3.78; Jayanagar 367 @ 3.76 |
| Which cuisines are oversupplied / rare but highly rated? | Oversupplied: North Indian, Chinese, South Indian, Fast Food, Biryani. Rare and highly rated: European, Mediterranean, Japanese, Asian, Korean, Steak. Best mid-priced pick: Italian | North Indian 5,036 @ 3.57; Chinese 3,589 @ 3.54; Biryani 1,752 @ 3.51. European 110 @ 4.16 (₹1,500); Mediterranean 89 @ 4.20 (₹1,500); Japanese 46 @ 4.22 (₹1,575); Italian 552 @ 3.88 (₹700, 61% online) |
| Which price range for two gets the best ratings? | ₹1,000+ rates highest; **₹600–1000 is the best for a fixed budget** | 1000+ 1,044 outlets @ 4.03 (35% online); 600–1000 2,201 @ **3.66** (66% online, 93 median votes); 300–600 5,989 @ 3.55 (57% online, 20 votes); under 300 3,206 @ 3.55 (43% online, 8 votes) |

City KPIs (restaurant table): **12,499** unique restaurants · **3.63** average rating (9,320 rated) · **52.8%** take online orders · **₹400** median cost for two.

---

## Notebook and cleaning steps

Open **`zomato_analysis.ipynb`** (already executed, with charts inside). Each chart is followed by a **"So the business should…"** line.

1. **Load and inspect.** The file is 574 MB, so it is inspected in chunks: shape `(51717, 17)`, dtypes and null counts for all 17 columns. Kept: `address, name, online_order, book_table, rate, votes, location, rest_type, cuisines, approx_cost(for two people), listed_in(type), listed_in(city)`. Dropped: `url`, `phone`, `reviews_list`, `menu_item` (long text / contact data) and `dish_liked` (54% missing).
2. **Clean the rating.** `rate` values that are not `x.y/5`: `NEW` (2,208) and `-` (69), plus 7,775 already missing. `NEW` and `-` → null, strip `/5`, convert to float (`rating`).
3. **Clean the cost.** Remove commas from `approx_cost(for two people)` (`"1,200"` → `1200`), convert to float, rename to `cost_for_two`.
4. **Fix duplicates.** Full table (51,717 rows, one per restaurant × listing type; 85 exact duplicate rows) vs **restaurant table** (12,499 rows, one per name + address; average 4.1 listing rows per restaurant). Only the restaurant table is used for counts, ratings, cuisines and price bands.
5. **Online vs offline.** Average rating and median votes per `online_order`; box plot of rating by `online_order`.
6. **Area analysis.** Per `location`: restaurant count, average rating, median cost, % online, median votes; interactive scatter (log count vs avg rating, bubble = median cost, shaded top-left opportunity zone).
7. **Cuisine analysis.** Split `cuisines` on `,`, `explode()`, count restaurants and average rating per cuisine; interactive bar with a Most common / Highest rated dropdown.
8. **Price bands.** `Under 300`, `300-600`, `600-1000`, `1000+` with average rating, count, % online and median votes; bar chart with the recommended band in red.
9. **Recommendation.** Checks the area × cuisine × band combination directly in the restaurant table.

### Files

```
zomato.csv                      raw Kaggle file (574 MB, excluded by .gitignore)
.gitignore                      keeps zomato.csv and Python/Jupyter caches out of git
zomato_analysis.ipynb           executed notebook: cleaning + analysis + interactive charts
index.html                      GitHub Pages landing page; opens the dashboard
README.md                       this file
pipeline.py                     cleaning + aggregate tables (writes data/ and outputs/summary.json)
inspect_raw.py                  low-memory chunked inspection of the raw 574 MB file (writes outputs/raw_inspection.json)
build_notebook.py               builds the notebook cells (then execute with nbconvert)
build_dashboard.py              builds dashboard/index.html from data/ + dashboard/template.html
stress_test.py                  stress test: alternative dedupe + rating minimums (writes outputs/stress_test.json)
dashboard/index.html            one-page interactive dashboard (self-contained, offline)
dashboard/dashboard.png         dashboard screenshot
dashboard/template.html         dashboard HTML/CSS/JS template
data/zomato_full_clean.csv      cleaned full table, one row per listing (12 columns, price_band added)
data/zomato_clean.csv           cleaned restaurant table, one row per name + address (used by the dashboard)
data/area_stats.csv             per-location stats
data/cuisine_stats.csv          per-cuisine stats
data/price_band_stats.csv       per-price-band stats
data/online_vs_offline.csv      online vs offline summary
data/dashboard_payload.json     aggregated JSON embedded in the dashboard
outputs/summary.json            city KPI summary
outputs/raw_inspection.json     raw-file inspection (shape, dtypes, null counts)
```

### Reproduce

```bash
python pipeline.py            # data/ tables + outputs/summary.json
python build_dashboard.py     # dashboard/index.html
python build_notebook.py      # notebook cells
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=900 zomato_analysis.ipynb
```

The notebook also rewrites `data/zomato_full_clean.csv` and `data/zomato_clean.csv`.

---

## “So the business should…” lines

- **Online vs offline:** take online orders. Online-order restaurants average 3.65 stars vs 3.59 and have 6.6× the median votes (52 vs 8).
- **Areas:** open in Koramangala 5th Block — 267 restaurants, 3.91 average rating (city 3.63), 61% online, 128 median votes.
- **Cuisines:** avoid North Indian, Chinese, South Indian, Fast Food and Biryani (crowded, at or below 3.63); pick Italian — 552 outlets, 3.88 average, ₹700 median cost for two, 61% online, and 4.03 average across the 20 Italian outlets in Koramangala 5th Block.
- **Price:** charge ₹600–1000 for two — 3.66 average rating, 66% online (highest of any band), 93 median votes; the recommended combo (Italian in Koramangala 5th Block at ₹600–1000) has 11 outlets averaging 4.15.

---

## Stress test of the recommendation

`stress_test.py` re-runs the pick under **10 scenarios** (results in `outputs/stress_test.json` and `outputs/stress_test_log.txt`):

- **Dedupe rule:** `D0` = first row per name + address (the rule used above); `D1` = prefer a row with a rating, then the row with the most votes.
- **Rating minimum:** a rating counts only if the restaurant has at least **10, 25, 50 or 100 votes**.
- **Outlet gates:** area ranking only with **50 / 100 / 150 / 200 / 250 rated outlets**; cuisine ranking with **50 / 100** rated outlets; cuisines inside the ₹600–1000 band with **30** rated outlets.

**What the new dedupe changes:** 187 restaurants gain a rating (9,320 → 9,507 rated), 1,161 restaurants get a different rating value and 265 a different cost. City average stays **3.626**, median cost **₹400**, online share 52.8% → 52.6%. Koramangala 5th Block goes 3.91 → **3.93**, Italian stays **3.88**, the combo stays **11 outlets at 4.15**. No conclusion moves.

| Pick | Verdict | Evidence across scenarios | Weak point |
|---|---|---|---|
| **Area: Koramangala 5th Block** | **Holds** | Rank **1** among areas with 100+ rated outlets in all 10 scenarios (3.91–4.18); also rank 1 at 150+ and 200+ rated outlets (239–244 rated). At votes ≥ 25 it is also rank 1 among areas with 50+ rated outlets. | With a 50+ rated gate and 0–10 vote minimum it is **rank 2 behind Lavelle Road** (4.07, 52 rated, median ₹1,200 for two, 32% online — a premium market). At a 250+ rated gate it drops out (only 239–244 rated outlets; Indiranagar 3.79 leads). |
| **Price: ₹600–1000 for two** | **Holds, with a caveat** | Best non-premium band at vote minimums 0, 10 and 25 in both dedupes (3.66–3.73 vs 3.55–3.66 for cheaper bands); highest online share (66%) and highest median votes (93) at every threshold. | At votes ≥ 50 and ≥ 100 the **Under ₹300 band edges ahead** (3.82 vs 3.78; 3.91 vs 3.84) — but on a much smaller, high-vote tail (569 / 304 outlets vs 1,343 / 1,073), with 42.5% online and 8 median votes against 93. |
| **Cuisine: Italian** | **Holds as a defensible pick, weakest link** | In the exact cell (Koramangala 5th Block, ₹600–1000) it has 11 rated outlets at **4.15** (4.33–4.34 at votes ≥ 50), 2nd of the cuisines with 5+ rated outlets there (American, 4.44, has only 5); it has the deepest sample in that cell. Citywide in the band it ranks 5–11 of 20–30 cuisines (3.83–4.02) and 6–9 among affordable cuisines. | It is **not the top-rated cuisine**. At base thresholds these rate higher in the ₹600–1000 band: American 4.03 (73 outlets), Asian 4.01 (34), Burger 4.00 (94), Steak 3.99 (32), Healthy Food 3.98 (36); under D1, Burger 4.02 leads and Italian is 3.84 (11th). The combo average rests on **11 outlets**, a small base. |

**Bottom line:** the area and price band hold under every reasonable variation. Italian is not the highest-rated option on paper (American and Burger beat it on rating in the same band), but it has the largest comparable sample in the exact area-and-band cell and its rating rises with stricter vote minimums. Keep the pick, and present American or Burger as the main alternatives if the client prefers the highest rated cuisine over the deepest evidence.

---

## Interview questions

### 1. Why did your row count drop after removing duplicates, and which table did you use for which question?

The raw file has **51,717 rows**, but only **12,499 unique name + address pairs**. Zomato lists the same restaurant once for every `listed_in(type)` it appears in (Delivery, Dine-out, Buffet, Desserts, Cafes, Drinks & nightlife, Pubs and bars). Each restaurant has **4.1 listing rows on average** (median 3, maximum 34). For example, Jalsa appears 11 times. Deduplicating does not delete restaurants; it removes the many-to-many duplication between restaurants and listing types.

- **Full table (`df`)** — used only for questions about listing types (for example, how many listings are "Delivery" vs "Dine-out").
- **Restaurant table (`rest`, one row per name + address)** — used for every count, rating, cuisine and price-band question, so a restaurant with seven listing types is not counted seven times and does not pull the averages.

Deduplicating on `name + address` keeps separate branches of the same chain (different addresses) as separate restaurants.

### 2. How did you handle "NEW" ratings, and how would dropping them vs filling them change your answer?

`rate` held `NEW` (2,208 rows — a new restaurant with no rating yet) and `-` (69 rows), on top of 7,775 missing values. I turned both into nulls, then stripped `/5` and converted to float. In the restaurant table **9,320 of 12,499 restaurants (74.6%) have a rating**; 3,179 (25.4%) do not, and those unrated restaurants have a median of 0 votes.

- **Dropping them from averages (what I did):** every average rating in the report is the average of *rated* restaurants. This keeps the rating honest and is why I also show the `rated` count and the share of unrated outlets per band (38.8% under ₹300, 11.9% in ₹600–1000, 4.8% in ₹1,000+). New outlets are concentrated in the cheapest bands.
- **Filling them with 0:** would drag averages down and distort the online vs offline gap, because unrated restaurants are mostly offline — **86.4% of online-order restaurants are rated, against 61.3% of offline ones**. Averages would no longer be comparable across groups.
- **Filling them with the mean:** hides the fact that one in four listed restaurants has no rating yet.

The right choice for a "what rating should I expect" question is to leave them as nulls, report the rated base, and mention the missing share.

### 3. Online-order restaurants have better ratings. Does online ordering cause that? What else could explain it?

No — this data cannot show cause. It is a single cross-section of Zomato listings, and the rating gap is small (+0.06). Plausible explanations other than causation:

- **Confounding by price and format:** the ₹1,000+ band averages 4.03 and only 35% of it takes online orders; restaurants that also take table bookings rate 4.08–4.15. Online ordering still adds +0.06 to +0.12 within every price band, so price is not the whole story, but it is part of it.
- **Reverse causality / success:** busier, better-run restaurants adopt online ordering; online ordering does not make them better.
- **Vote volume and stability:** online restaurants have a median of 52 votes vs 8. Ratings based on many votes are more stable; with 8 votes a single bad review moves the average a lot, and a new restaurant with one bad review is more likely to stay low.
- **Selection and visibility:** Zomato pushes online-ready outlets, and restaurants that are already organised enough to run online delivery also run better kitchens.
- **Area and chain effects:** online share differs by area (Nagawara 85.6%, Lavelle Road 32.1%), and areas differ in average rating.

To test causation you would need an experiment (for example, a staggered rollout of online ordering) or panel data before and after a restaurant joins the platform.

### 4. This data is from listings, not real orders. What can't you conclude from it?

- **Sales, revenue, profit or margin:** no order counts, no average order value, no rent or staff cost. Ratings and votes are not sales.
- **Real demand by cuisine or area:** cuisine supply and ratings are not units sold; popular cuisines may still be profitable and rare ones may have too few customers.
- **Whether a specific new restaurant would succeed:** competition, location quality, rent and execution are not in the data.
- **Who the customers are:** no demographics, no repeat-purchase or loyalty data, and Zomato users are not all diners.
- **Causality:** no evidence that online ordering, a cuisine or a price causes a higher rating.
- **Current market conditions:** this is a snapshot of listings (about 2019) and may not reflect Bengaluru today.
- **Exact prices or costs:** `approx_cost(for two people)` is an approximate, self-reported figure.
- **Ratings for the whole market:** 25.4% of restaurants have no rating and 15% of raw `rate` values are missing; the rated sample skews to older, busier and online restaurants.
- **Why restaurants closed or survived:** the file lists current listings only (survivorship bias), and addresses are grouped into Zomato's own `location` labels, not true trade areas.
