# Methodology and Analytical Boundaries

The project uses a point-in-time Jumia Nigeria listing snapshot to study the online smartphone marketplace.

## Scope

The source contains 1,960 rows. A conservative classification rule excludes only obvious non-phone rows such as tablets, headphones, calculators, and accessory-only listings. The current analytical population contains **1,908 smartphone-candidate rows**.

## Supported analysis

The dataset supports:

- listing share by brand;
- advertised price distributions;
- project-defined price segments;
- advertised markdown patterns;
- official-store versus third-party presence;
- rating/review coverage where available;
- duplicate-title diagnostics;
- descriptive marketplace analysis.

## Unsupported claims

The dataset does not contain units sold, revenue, stock, conversion, seller revenue, or national market share.

## Data-quality approach

Raw data is preserved separately from transformations. Cleaning, scope classification, validation, analysis, and reporting are separated into reusable modules.

The historical scraper concatenated the fixed rating scale and review count. For example, `4.1 out of 5861` is repaired as rating 4.1/5 with 861 reviews. Invalid product/login URLs are treated as missing.

Repeated exact titles are flagged rather than automatically deleted because they may represent different offers or sellers.

## Statistical interpretation

Engagement correlations are exploratory. Channel comparisons are descriptive because official-store and third-party listings differ in brand and product mix.

## Price modelling

### Population

The model is fitted to exactly the population the analysis describes. `is_smartphone_candidate()` decides what counts as a phone, so the 52 tablets, headphones and calculators that leaked into the category page are **excluded**, not flagged. From 1,960 raw rows: 15 exact duplicates removed, 3 rows without a price dropped, 52 non-phones excluded, leaving **1,890 smartphones** in **540 model families**.

### Target

`log(price_ngn)`. Prices run from ₦45,000 to ₦3,950,000 and are right-skewed; modelling raw naira lets a handful of ₦3M phones dominate the loss. All errors are reported back on the naira scale, so the headline figures stay interpretable.

### Validation

`GroupKFold(n_splits=5)`, grouped by model family — brand plus the first few meaningful title tokens, with colour words, capacities and similar noise removed.

A random split is not defensible here. 202 titles duplicate another title before normalisation, and far more are colour variants, so a random split lets the model memorise a handset in training and recognise it in test. Grouping removes that path. Both grouping behaviours (colour variants collapse, different handsets stay separate) are asserted in `tests/test_parse_specs.py`.

There is no time split because the scrape is a single snapshot with no reliable listing date. This is a limitation, not a choice.

The brand-median baseline is recomputed **inside each training fold**, never from the full dataset, so the baseline is held to the same standard as the models.

### Leakage removed

`Calculated Discount = (Old Price − Price) / Old Price`. Given old price and discount, the price is recoverable exactly. `Old Price`, `Old_Price_Num`, `Calculated Discount` and the formatted `Price` string are dropped inside `build_modelling_table()` rather than merely omitted downstream.

### Features

Numeric, each with a `*_missing` flag: `ram_gb`, `storage_gb`, `screen_in`, `battery_mah`, `rating`, `review_count`, `title_length`. Derived: `log2(storage)`, `log2(ram)`, since price responds to doublings rather than absolute gigabytes. Binary: `is_5g`, `official_store`. Brand: one-hot for brands with at least 10 listings, plus `brand_other`.

Missing values are never silently imputed; the companion flag lets the model treat an unparseable listing as its own signal.

### Models and results

| Approach | MAE (₦) | MedAE (₦) | MAPE | R² (log) | Within ±20% |
|---|---:|---:|---:|---:|---:|
| Global median | 322,814 | 149,687 | 69.2% | −0.028 | 18.3% |
| Brand median | 275,623 | 118,502 | 54.1% | 0.276 | 23.5% |
| Ridge | 154,171 | 59,871 | 27.9% | 0.813 | 47.7% |
| Gradient boosting | 155,936 | 49,078 | 26.0% | 0.819 | 53.3% |

Gradient boosting is the headline model: 43.4% below the brand-median baseline on MAE, and ahead of Ridge on median error, MAPE, R² and hit rate. No hyperparameter search was run — the settings are conventional defaults fixed before scoring, so these numbers are not the best of many attempts.

### Known weaknesses

| Segment | n | MAE (₦) | MAPE | R² (log) |
|---|---:|---:|---:|---:|
| Q1 cheapest | 481 | 25,473 | 21.0% | −0.15 |
| Q2 | 464 | 52,846 | 23.9% | −1.91 |
| Q3 | 473 | 104,573 | 26.3% | −1.77 |
| Q4 priciest | 472 | 441,700 | 32.6% | −0.19 |
| Apple | 26 | 1,481,957 | 56.6% | −6.06 |
| Specs missing | 85 | 239,661 | 41.8% | 0.70 |

Negative R² inside every price band is the key caveat: the overall R² comes from separating cheap phones from expensive ones, not from ranking phones within a band.

### Interpretation boundary

Coefficients and feature effects describe how this marketplace advertises phones. They are not component costs, and nothing here establishes causation. The model predicts **asking prices**, not transaction prices.
