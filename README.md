# FinBERT Sentiment and Stock Returns

This project studies the relationship between financial news sentiment and stock returns.

The workflow is split into two parts:

1. `sentiment_data_pipeline.py`
   Builds a sentiment-enriched dataset by combining:
   - news headlines
   - FinBERT sentiment scores
   - VADER sentiment scores
   - stock price context from Yahoo Finance

2. `sentiment_return_modeling.ipynb`
   Uses the generated sentiment dataset to engineer features and explore whether sentiment signals help explain or predict stock return behavior.

## Project Goal

The main question behind this repository is:

Can sentiment extracted from financial news be related to short-term stock returns?

To explore that question, the project:
- collects stock news headlines
- assigns sentiment labels using FinBERT
- adds a second sentiment baseline using VADER
- joins those signals with stock price information
- engineers weekly sentiment-based features
- trains classification models on return-based targets

## Repository Structure

- [sentiment_data_pipeline.py](c:/Users/kshit/FinBERT_project/sentiment_data_pipeline.py)
  Main data-building script. This is the cleaned replacement for the earlier exploratory notebook work.

- [sentiment_return_modeling.ipynb](c:/Users/kshit/FinBERT_project/sentiment_return_modeling.ipynb)
  Main analysis and modeling notebook. This notebook loads the sentiment dataset, engineers features, and runs modeling experiments.

- [headlines_sentiment_both_0115.xlsx](c:/Users/kshit/FinBERT_project/headlines_sentiment_both_0115.xlsx)
  Saved sentiment dataset containing headlines, price context, FinBERT labels/scores, and VADER outputs.

- [ticker_final_data.pkl](c:/Users/kshit/FinBERT_project/ticker_final_data.pkl)
  A preprocessed pickle artifact used in earlier exploratory work. It is ignored in version control.

- [requirements.txt](c:/Users/kshit/FinBERT_project/requirements.txt)
  Python dependencies for the pipeline script and notebook.

- [`.gitignore`](c:/Users/kshit/FinBERT_project/.gitignore)
  Ignores the virtual environment, Python cache files, and the pickle artifact.

## End-to-End Workflow

### 1. Data Construction

The script `sentiment_data_pipeline.py` is responsible for building the main dataset.

At a high level, it does the following:

1. loads the FinBERT model and VADER sentiment analyzer
2. gets a list of S&P 500 tickers
3. optionally filters to a custom ticker list
4. fetches stock-related headlines
5. adds nearby stock price values such as previous close, current open, current close, and next open
6. cleans headline text
7. scores each headline with:
   - FinBERT
   - VADER
8. exports the final dataset to Excel

### 2. Modeling and Analysis

The notebook `sentiment_return_modeling.ipynb` takes the sentiment dataset and turns it into modeling features.

The notebook includes:
- numeric encoding of FinBERT labels
- grouping news by ticker and week
- weekly feature engineering from sentiment distributions
- merging with historical price data
- correlation analysis between engineered features
- clustering-based exploration
- target construction based on future return buckets
- model training using:
  - SVM with RBF kernel
  - Random Forest
  - XGBoost
- model interpretation using feature importances and partial dependence plots

## Dataset Contents

The main dataset file is `headlines_sentiment_both_0115.xlsx`.

Important columns include:
- `Ticker`
- `Date`
- `Time`
- `Headline`
- `Prev Close`
- `Curr Open`
- `Curr Close`
- `Next Open`
- `sentiment_label`
- `sentiment_score`
- `neg`
- `neu`
- `pos`
- `compound`

### Meaning of sentiment columns

- `sentiment_label`
  FinBERT sentiment class, typically `Positive`, `Neutral`, or `Negative`

- `sentiment_score`
  FinBERT confidence score for the predicted label

- `neg`, `neu`, `pos`, `compound`
  VADER sentiment outputs used as a second sentiment baseline

### Meaning of price columns

- `Prev Close`
  previous trading day closing price

- `Curr Open`
  market open price on the news date

- `Curr Close`
  market close price on the news date

- `Next Open`
  next trading day open price

These values are useful for constructing short-horizon return and gap features.

## How To Set Up

Create and activate a virtual environment, then install the requirements.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## How To Run The Data Pipeline

### Default run

```powershell
python sentiment_data_pipeline.py
```

This runs the full data pipeline and writes the default output Excel file.

### Run for a smaller list of tickers

```powershell
python sentiment_data_pipeline.py --tickers AAPL,MSFT,NVDA,AMZN,META
```

### Run with a custom output filename

```powershell
python sentiment_data_pipeline.py --output-file my_sentiment_output.xlsx
```

### Run with a local input file

The script also supports a local input mode for testing. The input file must contain:
- `Ticker`
- `Date`
- `Time`
- `Headline`

Example:

```powershell
python sentiment_data_pipeline.py --input-file my_headlines.xlsx --output-file test_output.xlsx
```

## Command Line Options

`sentiment_data_pipeline.py` currently supports:

- `--target-date`
  Earliest article date to keep, in `YYYY-MM-DD` format

- `--output-file`
  Output Excel filename

- `--max-tickers`
  Optional cap on the number of tickers for smaller runs

- `--tickers`
  Comma-separated list of tickers for targeted runs

- `--input-file`
  Local CSV or Excel file with headline data for testing

## Notes About Live Data Collection

There are a few practical constraints when running the live scraping path:

- FinBERT model loading requires access to Hugging Face unless already cached locally.
- Price data is pulled from Yahoo Finance through `yfinance`.
- Live headline collection may be rate-limited by the upstream source.

In testing, the pipeline logic worked correctly, but live headline scraping could return rate-limit errors from Finviz. For that reason, the local input mode is useful for validating the pipeline quickly without depending on live scraping behavior.

## Modeling Notebook Summary

The notebook is best understood as a research notebook rather than a production training pipeline.

It focuses on:
- exploring how weekly sentiment aggregates behave
- examining correlations among engineered features
- creating return-based labels such as strong sell to strong buy
- comparing multiple model families on the same engineered feature set

This makes it a good presentation artifact for the "sentiment versus returns" question, because it shows:
- how features were constructed
- how targets were defined
- how the prediction problem was framed
- which model families were tested

## Why There Are Two Main Files

The repository intentionally separates:

- data generation
  in `sentiment_data_pipeline.py`

- analysis and modeling
  in `sentiment_return_modeling.ipynb`

This keeps the project easier to explain:

- the script answers "how was the dataset built?"
- the notebook answers "what did we learn from the dataset?"

## Current Status

At this point, the repository is organized around the core project story:

- build a sentiment dataset from financial headlines
- relate that sentiment to stock return behavior
- analyze the relationship with engineered features and predictive models

The codebase has been cleaned to remove older side experiments so the remaining files reflect the main project directly.
