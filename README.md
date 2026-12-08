# Jumia Nigeria Smartphone Market Analysis

I built this project to collect smartphone listings from Jumia Nigeria and use them for a practical market analysis.

It started as a web-scraping and EDA project, but while reviewing it I found several problems in the original data — especially with review counts, product links, duplicate listings and non-phone products appearing in the category. I rebuilt the project so that the cleaning, validation and analysis steps are easier to follow and reproduce.

## What I worked with

The original scrape contained **1,960 listings**.

After checking the product names, I found **52 obvious non-phone listings** such as tablets, headphones, calculators and accessories. I excluded those from the smartphone analysis, leaving **1,908 smartphone listings**.

One important thing about this dataset:

> It contains product listings, not sales transactions.

That means I can analyze things such as prices, listing presence, discounts and seller type, but I cannot use it to claim actual units sold, revenue or Nigerian smartphone market share.

## What I found

A few results stood out:

- **Samsung makes up 44.2% of the smartphone listings** in the dataset.
- The top five brands — Samsung, Xiaomi, Tecno, Infinix and Itel — make up about **76.9%** of all smartphone listings.
- The overall **median advertised price is ₦290,000**.
- The largest price group is the **₦150,000–₦300,000 range**, which contains about **31.6%** of listings.
- Only about **8.3%** of listings are marked as official-store products.
- About **60.6%** of listings show a discount compared with the displayed old price.
- Among discounted listings, the median discount is about **18.1%**.
- Only **33.3%** of listings have usable rating/review information.
- About **19.1%** of rows belong to a product title that appears more than once.

A more detailed write-up is available in [reports/analysis_findings.md](reports/analysis_findings.md).

## Brand price differences

The median advertised prices also show how differently the brands are positioned in this snapshot:

| Brand | Median advertised price |
|---|---:|
| Itel | ₦128,999 |
| Tecno | ₦179,999 |
| Infinix | ₦185,000 |
| Xiaomi | ₦219,999 |
| Samsung | ₦385,000 |
| Google | ₦1,340,000 |
| Apple | ₦2,650,000 |

These are listing prices from the scraped data, not average selling prices.

## A data problem I had to fix

The original scraper captured the rating and review count together.

For example:

```text
4.1 out of 5861
```

At first glance, that can look like 5,861 reviews.

But the actual meaning is:

```text
rating = 4.1 out of 5
review_count = 861
```

I updated the parser to separate the fixed `out of 5` part from the review count and added tests for cases like this.

I also found that many of the old product URLs were either blank or pointed to Jumia's login page rather than the product itself. Instead of treating those as valid links, the cleaning step now marks them as missing.

## Project workflow

```text
Jumia listings
      ↓
Python scraper
      ↓
Raw CSV
      ↓
Cleaning and normalization
      ↓
Data-quality checks
      ↓
Processed dataset
      ↓
Python analysis + SQL + dashboard
```

## Project structure

```text
src/
  scraper.py
  cleaning.py
  validate.py
  pipeline.py
  analysis.py
  build_sqlite.py
  build_dashboard.py
  parse_specs.py      spec extraction from seller-written titles
  model_data.py       modelling table, built on the cleaning rules above
  features.py         feature matrix with explicit missingness flags
  model.py            baselines, Ridge, gradient boosting, GroupKFold
  evaluate.py         naira-scale scoring and segment breakdowns

scripts/
  run_model.py
  make_model_charts.py

notebooks/
  market_analysis.ipynb

sql/
  analysis_queries.sql

dashboard/
  jumia_market_dashboard.html

reports/
  analysis_findings.md
  model_metrics.json
  model/              out-of-fold predictions and charts

docs/
  data_dictionary.md
  methodology.md

tests/
  test_cleaning.py
  test_parse_specs.py
  test_model_data.py
```

The older notebook and files are still in the repository for project history, but the folders above contain the cleaned-up version of the project.

## Data checks

The processing pipeline now checks the main fields before analysis.

| Check | Result |
|---|---|
| Rows processed | Pass |
| Numeric price coverage | 99.8% |
| Rating values within 0–5 | Pass |
| Review counts non-negative | Pass |
| Discounts within valid range | Pass |
| Brand coverage | 100% |
| Cleaning/parser tests | 6 passed |

## Official store vs third-party listings

Third-party sellers make up about **91.7%** of the smartphone listings in this snapshot.

Rating information is available for around **77.2%** of official-store listings compared with **29.4%** of third-party listings.

I treat this as a descriptive difference only. The two groups contain different brands and products, so it would be misleading to claim that being an official store causes better ratings or more reviews.

## Dashboard

The rebuilt dashboard is generated from the processed dataset:

```text
dashboard/jumia_market_dashboard.html
```

It includes brand listing share, price-segment mix, median advertised prices, official-store share and rating-data coverage.

## Tools used

- Python
- Pandas
- NumPy
- Requests
- BeautifulSoup
- Matplotlib
- SQLite / SQL
- Pytest
- Git and GitHub

## How to run it

Install the requirements:

```bash
pip install -r requirements.txt
```

Run the tests:

```bash
python -m pytest -q
```

### macOS / Linux

Process the historical dataset:

```bash
PYTHONPATH=src python src/pipeline.py
```

Build the SQLite database:

```bash
PYTHONPATH=src python src/build_sqlite.py
```

Build the dashboard:

```bash
PYTHONPATH=src python src/build_dashboard.py
```

### Windows PowerShell

```powershell
$env:PYTHONPATH="src"
python src/pipeline.py
python src/build_sqlite.py
python src/build_dashboard.py
```

The SQL queries are in:

```text
sql/analysis_queries.sql
```

A fresh scrape can be run with:

```bash
python src/scraper.py --pages 50 --delay 1
```

Because websites change over time, the scraper selectors may need to be updated if Jumia changes its page structure.

## Predicting listing prices

Having cleaned the listings, I wanted to know how much of a phone's advertised price is explained by the specifications in its title. So I built a price model on the same phones. It uses 1,890 of the 1,908 listings above, after removing 15 exact duplicates and 3 listings without a price.

![Models compared against the baseline](reports/model/model_vs_baseline.png)

Out-of-fold results:

| Approach | MAE (₦) | Median AE (₦) | MAPE | R² (log) | Within ±20% |
|---|---:|---:|---:|---:|---:|
| Global median *(baseline)* | 322,814 | 149,687 | 69.2% | −0.03 | 18.3% |
| Brand median *(baseline)* | 275,623 | 118,502 | 54.1% | 0.28 | 23.5% |
| Ridge | 154,171 | 59,871 | 27.9% | 0.813 | 47.7% |
| **Gradient boosting** | **155,936** | **49,078** | **26.0%** | **0.819** | **53.3%** |

**Gradient boosting cuts mean absolute error 43.4% below the brand-median baseline.** Ridge has a marginally lower mean error, but gradient boosting wins on median error, MAPE, R² and hit rate, so it is the model I would use. I have kept both because the comparison is the evidence.

The baselines matter more than the models. "Look up the brand's median price" needs no machine learning and gets MAE ₦275,623. Anything that cannot clear that bar is decoration.

### How it is validated

A random split would make this look far better than it is. The same handset appears many times with different colours, sellers and bundles, so a random split puts a Galaxy A56 in training and the same phone in black in the test set, and the model scores well by memorising.

Rows are therefore grouped into **540 model families** — brand plus the first few meaningful title tokens — and validated with `GroupKFold`, so a handset seen in training never appears in the test fold.

I also drop `Old Price` and `Calculated Discount` before modelling. `Calculated Discount = (Old Price − Price) / Old Price`, so given those two columns the price is recoverable by arithmetic. They are removed inside `build_modelling_table()` rather than merely left out of the feature list, so a later change cannot reintroduce them by accident.

The model uses `is_smartphone_candidate()` — the same rule as the analysis — so the 52 tablets, headphones and calculators are excluded rather than flagged. A Redmi Pad priced like a tablet teaches the model nothing about phones.

### Where it fails

![Error by price band](reports/model/error_by_price_band.png)

- **Premium phones break it.** The priciest quartile carries MAE ₦441,700 and R² of −0.19. Apple is the worst brand by far: MAE ₦1,481,957 and R² −6.06 across 26 listings.
- **Within-band ordering is poor.** R² inside each individual quartile is negative (−0.15, −1.91, −1.77, −0.19). Overall R² of 0.819 comes almost entirely from separating cheap phones from expensive ones. The model answers "roughly what should this cost?" and not "which of these two is dearer?".
- **Unparseable titles cost accuracy.** Listings where RAM and storage could not be read have MAPE 41.8% against 25.2% for parsed ones.

### Reading specs out of the titles

The specifications only exist in seller-written titles, and no two sellers write them the same way:

```text
"128GB ROM + 8GB RAM"        storage first, both labelled
"8GBRAM/256GB ROM"           no space before RAM
"(256GB + 8GB)"              unlabelled, storage first
"128+4GB"                    unit only on the second number
"256+8"                      no units at all
"6G+128G"                    single-letter unit
"2 Go De Ram/64 Go De Rom"   French
"12GB - 1TB"                 terabyte storage
```

Final parse rates: RAM 96.4%, storage 98.0%, screen 78.7%, battery 37.4%.

Two mistakes I made and then fixed, both now covered by tests:

1. **`4G` and `5G` are network generations, not capacities.** Treating a bare `G` as gigabytes read "Galaxy S20 5G" as 5GB of RAM. It corrupted about a fifth of the rows, and because the wrong values were plausible it *raised* the apparent parse rate from 92.0% to 95.3%. A rising parse rate is not evidence of a better parser.
2. **Camera specs look like memory.** `(50/8)MP` contributed an `8` that became 8GB of RAM. An unlabelled pair is now only accepted when one side is a real storage size of 32GB or more, which megapixel counts never are.

### Running the model

```bash
python scripts/run_model.py          # validate and write reports/
python scripts/make_model_charts.py  # charts
pytest -q                            # 37 tests
```

Every number above comes from `reports/model_metrics.json`.

## Limitations

There are a few things I would not use this dataset to claim:

- actual sales volume;
- revenue;
- inventory levels;
- conversion rates;
- national smartphone market share.

The dataset is also a single snapshot, so it cannot show how prices or product availability changed over time.

Rating/review data is incomplete, and the historical product URLs were not captured correctly.

The price model inherits all of this. It is fitted to asking prices in a single snapshot, so it cannot say anything about price movement or about what buyers actually paid. Samsung is 44% of the listings, so it is mostly fitted to Samsung's pricing logic. No hyperparameter search was run, so the figures are a floor rather than a ceiling.

I kept repeated product titles in the dataset and flagged them instead of automatically deleting them because the same title may represent different sellers or offers.

## What this project shows

For me, the main value of this project is that it goes beyond making charts from a ready-made CSV.

I had to collect the data, find problems in the original scrape, clean and validate the fields, decide what should and should not be included in the analysis, query the data with SQL and then present the results in a dashboard.

A useful future extension would be to collect new snapshots over time so I could compare price changes and see which models enter or leave the marketplace.
