# Home Credit Risk Modeling

An educational, end-to-end machine learning portfolio project for predicting
credit default risk with the [Home Credit Default Risk dataset on Kaggle](https://www.kaggle.com/competitions/home-credit-default-risk).

## Overview

### Business problem

Lenders need to estimate the likelihood that an applicant will default so they
can make consistent, responsible, and data-informed credit decisions. This
project will investigate the data and develop a reproducible modeling workflow
for that prediction problem.

### Prediction objective

The model will predict the `TARGET` outcome of a loan application, using only what
was known when the application was made. A second stage will turn the predictive
work into a credit scoring system.

## Planned methodology

The project will be developed incrementally:

1. Assess data quality, schema, missingness, and class balance.
2. Clean and document the input data without leaking information across splits.
3. Explore distributions, relationships, and potential data-quality issues.
4. Engineer and document features using training data only where appropriate.
5. Compare baseline and candidate models with consistent validation.
6. Tune selected models with reproducible hyperparameter searches.
7. Validate the final approach and interpret its predictions.

## Repository structure

```text
├── data/raw/                  # Original Kaggle files (not committed)
├── docs/                      # Data dictionary with the statistical type of each variable
├── notebooks/01_ida.ipynb     # Initial data analysis
├── src/credit_risk/           # Table profiling, run cache, paths and plot theme
├── pyproject.toml             # Project metadata and dependencies
├── uv.lock                    # Locked dependency versions
└── README.md
```

The profiling script writes its results to `models/runs/`, which is not committed.

## Local setup

Python 3.11 and [uv](https://docs.astral.sh/uv/) are used. Download the data first
(next section), then run from the repository root:

```bash
uv sync
uv run python -m credit_risk.profile_tables
```

The script takes about two minutes. Then open `notebooks/01_ida.ipynb` in VS Code
with the `.venv` interpreter and run all cells. Saving the figures as images needs
Google Chrome.

## Dataset download

The dataset is not included in this repository. Create a Kaggle account, open
the [Home Credit Default Risk competition](https://www.kaggle.com/competitions/home-credit-default-risk),
accept its rules, and download the files manually. Unzip the downloaded files
into `data/raw/`. Do not commit the files or Kaggle credentials; the project's
`.gitignore` protects both.

## Reproducibility principles

- Keep the Python version and dependencies declared in `pyproject.toml`.
- Record meaningful methodology and modeling decisions.
- Separate training, validation, and test data before fitting transformations.
- Fit preprocessing and feature engineering on training data only.
- Keep raw data immutable and generated artifacts outside version control.
- Use deterministic random seeds where a future analysis requires randomness.

## Project status

**In development**

The notebook covers the context of the problem and the unit of observation of each
table. Its interpretation is still being written, and there are no modeling results
yet.
