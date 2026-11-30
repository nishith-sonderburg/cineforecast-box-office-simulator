# CineForecast | Box Office Intelligence

**[Launch the live simulator](https://nishith-sonderburg.github.io/cineforecast-box-office-simulator/)**

A pre-release film revenue forecasting studio, with reproducible regression training, interactive scenario modeling, and auditable source records.

## Source-backed dataset

The active training data contains **464 films released between 2000 and 2023**, fetched directly from the Wikidata Query Service on 30 November 2026 (UTC). The original manually assembled sample has been replaced.

- [Data CSV](data/movies.csv) — each row retains its Wikidata entity URL and budget/gross statement identifiers.
- [Provenance and exact SPARQL query](data/provenance.json) — retrieval timestamp, row count, split and limitations.
- [Wikidata data license](https://www.wikidata.org/wiki/Wikidata:Copyright) — CC0.
- [Production cost P2130](https://www.wikidata.org/wiki/Property:P2130), [box office P2142](https://www.wikidata.org/wiki/Property:P2142), and [box office qualifier P3005](https://www.wikidata.org/wiki/Property:P3005) — only explicitly worldwide, USD-denominated gross statements are selected.

Rows with conflicting amounts, unsupported genres or missing/invalid financial values are excluded. The source is community-maintained and figures are reported estimates, not audited accounts. The release month is derived from the earliest available qualifying date; the IP flag is a proxy for recorded series/predecessor/adaptation relationships. The source snapshot is historical, not a real-time ticket-sales feed.

## Run

Open `docs/index.html` in a modern browser, or use the hosted application above. No API key or external JavaScript dependency is required.

```sh
python -m pip install -r requirements.txt
python train.py
python -m unittest -v
node test-engine.js
```

Python 3.10+ and NumPy are needed for training. Node 18+ is optional for tests. The browser uses the committed model artifact. To retrieve a fresh candidate from the live Wikidata endpoint, run `python refresh_worldwide.py`. Review the candidate CSV and provenance before replacing `data/movies.csv` and `data/provenance.json`, then retrain.

## Methodology and results

Pre-release features are log production budget, year, cyclical release month, genre and IP proxy. The budget-multiple baseline is compared with four regularized log-revenue ridge models. Standardization and fitting use training data only; validation MAE determines the winner.

| Partition | Years | Records |
|---|---|---:|
| Training | 2000–2017 | 356 |
| Validation | 2018–2020 | 59 |
| Test | 2021–2023 | 49 |

The validation winner is ridge regression (alpha=10). Held-out MAE: **$148.16M**; RMSE: **$217.89M**; R²: **0.3015**. The empirical residual band covered 46 of 49 held-out observations (93.9%). These metrics measure agreement with source-reported values, not independently audited revenue. They indicate substantial prediction error. The scenario band is not a guaranteed interval.

Financial calculations: modeled cost = production + marketing; balance = gross × assumed distributor share − cost; break-even gross = cost / share; ROI = balance / cost. Marketing and share are scenario inputs, not learned predictors. Taxes, financing, distribution fees, ancillary revenue, inflation, competition and local-market differences are not modeled.

## Project structure

```
data/movies.csv       Active source-linked observations
data/provenance.json  Source, query, timestamp and limitations
refresh_worldwide.py  Live worldwide gross importer
refresh_data.py       Shared normalization and network helpers
train.py              Model fitting and evaluation
test_train.py         Model and source integrity tests
test_refresh_data.py  Importer normalization tests
test-engine.js        Browser inference parity and finance tests
docs/                 Static dashboard and generated model
.github/workflows/    Automated project checks
```

Educational, non-investment use. No fabricated observations are used for training. Artificial fixtures in unit tests are deliberately isolated from the dataset.
