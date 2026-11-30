# CineForecast | Box Office Intelligence

A pre-release movie earnings simulator. Explore worldwide theatrical gross, downside exposure and break-even with an interactive dashboard and reproducible Python model.

**[Launch the live simulator](https://nishith-sonderburg.github.io/cineforecast-box-office-simulator/)**

![CineForecast dashboard screenshot](docs/dashboard.png)

## Run the simulator

Open `docs/index.html` in a modern browser. No installation, API key, or network connection is needed. The browser uses the committed, generated model artifact.

To retrain and test:

```sh
python -m pip install -r requirements.txt
python train.py
python -m unittest -v
node test-engine.js
```

Python 3.10+ and NumPy are required for training. Node.js 18+ is optional for inference tests.

## What it does

- Enter production budget, genre, release month/year and existing IP status; the model estimates worldwide gross.
- Adjust marketing cost and assumed distributor share; the financial simulator calculates balance, ROI and break-even.
- Explore a residual-based scenario band, model evaluation metrics, and searchable held-out film predictions.
- Switch between the validation-winning model and the best validation-ranked ridge model. The winner in the included dataset is the budget-only baseline; it ignores genre, release timing and IP, while exploratory ridge uses those inputs.
- Inspect extrapolation warnings and data/model limitations.

## Methodology

The training target is nominal worldwide box office gross in USD millions. Inputs are available before release: log production budget, year, cyclical month encoding, genre and existing IP/sequel flag. The training-median gross-to-budget multiple is compared with log-target ridge regression using four regularization penalties. Scaling and fitting use only training data. Model selection uses validation MAE, with untouched 2021–2023 holdout metrics reported afterward.

| Partition | Years |
|---|---|
| Training | 2000–2017 |
| Validation | 2018–2020 |
| Test | 2021–2023 |

The selected model stays fitted on the training set. The scenario band uses the 10th and 90th percentiles of validation log residuals, transformed back to dollars; empirical test coverage is reported, not guaranteed.

The financial model uses: cost = production + marketing; balance = gross × effective share − cost; break-even gross = cost / share; ROI = balance / cost. Marketing and share are separate financial assumptions, not learned gross predictors. The balance excludes distribution fees, taxes, financing and ancillary/streaming revenue.

## Optional live-source import (Wikidata)

Run `python refresh_data.py` with an internet connection. No API key is required. This requests historical film budget and box-office statements in explicit US dollars, records the entity and statement IDs, available reference URLs and retrieval time, and rejects conflicting amounts. It writes `data/wikidata_movies.csv` and `data/wikidata_provenance.json` without replacing the existing data. The importer has offline normalization tests; live endpoint execution has not yet been verified. The current dashboard still uses the original educational sample until a retrieved dataset is reviewed and incorporated. Wikidata is community-maintained; a live retrieval is not a guarantee of accurate figures or live ticket sales.

## Data provenance and limitations

`data/movies.csv` contains a hand-assembled, selective sample of real film titles with **rounded, approximate and independently unverified** budget and gross figures, genre labels, months and IP flags. It is not a downloaded or audited third-party dataset. Individual figures can be independently checked against public industry reporting at [The Numbers](https://www.the-numbers.com/) or [Box Office Mojo](https://www.boxofficemojo.com/), neither of which was accessed to construct this project. No claim is made that the CSV reproduces either source.

The data favors major English-language films, uses nominal USD, and includes pandemic-era disruption. It does not model inflation, marketing effectiveness, screen counts, competition, star power or local-market effects. Treat predictions as educational scenarios, not investment-grade forecasts. The metrics quantify agreement with the included estimates, not independently validated accuracy.

## Project structure

```
data/movies.csv       Curated historical estimates
train.py             Reproducible training and model evaluation
test_train.py        Python unit tests
test-engine.js       Browser inference parity and edge cases
docs/index.html      Responsive dashboard
docs/styles.css      Visual design
docs/app.js          Interactive UI and charts
docs/engine.js       Pure prediction and finance functions
docs/model-data.js   Generated model and held-out evaluation
```

## Academic demonstration

This project demonstrates data cleaning, feature engineering, chronological validation, model selection, uncertainty estimation, software testing and interactive financial simulation. Review the methodology and limitations before presenting.
