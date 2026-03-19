# Sentiment Signals in Equity Returns

This project explores the relationship between financial news sentiment and short-term stock returns.

The repository is organized around two main steps:

1. building a sentiment-enriched headline dataset
2. analyzing whether those sentiment signals relate to future return behavior

The project uses:

- FinBERT for finance-specific sentiment classification
- VADER as a second sentiment baseline
- Yahoo Finance price data for return context
- machine learning models on engineered sentiment features

## Project Idea

The main idea behind this project is straightforward:

if news about a company is positive, negative, or neutral, does that show up in how the stock behaves over the next few days or weeks?

To study that, the project takes financial headlines, converts them into sentiment signals, aligns them with stock price data, and then builds features for modeling.

## Repository Structure

- `sentiment_data_pipeline.py`
  Main data-building script. This creates the structured dataset used later in the modeling notebook.

- `sentiment_return_modeling.ipynb`
  Main modeling and analysis notebook. This notebook takes the sentiment dataset, engineers features, defines return-based targets, and trains models.

- `headlines_sentiment_both_0115.xlsx`
  Saved dataset containing headline information, price context, FinBERT outputs, and VADER outputs.

- `ticker_final_data.pkl`
  Saved pickle artifact from earlier exploratory processing. It is ignored in version control.

- `requirements.txt`
  Python dependencies used by the script and notebook.

- `.gitignore`
  Ignores the local environment, Python cache files, and the pickle artifact.

## Workflow

The full workflow of the project is:

1. collect or load company news headlines
2. score each headline with FinBERT
3. score each headline with VADER
4. attach nearby stock price information
5. save the structured sentiment dataset
6. aggregate sentiment information by ticker and week
7. engineer features from those sentiment patterns
8. define future return classes
9. train classification models on those features

## Data Pipeline

The file `sentiment_data_pipeline.py` is responsible for creating the main dataset.

### What it does

At a high level, the script:

1. loads FinBERT and VADER
2. gets a universe of stock tickers or uses a user-specified list
3. fetches live headlines or reads a local input file
4. cleans headline text
5. scores the headlines using FinBERT
6. scores the same headlines using VADER
7. pulls nearby stock price information using `yfinance`
8. writes the final dataset to Excel

### Why this step exists

The modeling notebook needs structured numeric data, not raw text.

This script is the part of the project that converts:

- unstructured headlines

into:

- labeled sentiment observations
- confidence scores
- price-linked records

Without this step, the later modeling notebook would not have usable features to work with.

## Main Dataset

The main saved dataset is:

`headlines_sentiment_both_0115.xlsx`

This file connects the NLP portion of the project to the return-analysis portion.

### Important columns

- `Ticker`
  stock ticker associated with the headline

- `Date`
  headline date

- `Time`
  headline time

- `Headline`
  headline text used for sentiment scoring

- `Prev Close`
  previous trading day close

- `Curr Open`
  open price on the headline date

- `Curr Close`
  close price on the headline date

- `Next Open`
  next trading day open

- `sentiment_label`
  FinBERT sentiment label such as Positive, Neutral, or Negative

- `sentiment_score`
  FinBERT confidence score

- `neg`, `neu`, `pos`, `compound`
  VADER sentiment outputs

### Why these columns matter

The sentiment columns tell us how the model interprets the news.

The price columns give us a way to compare that news sentiment with market behavior immediately around the event.

That combination is the core of the project.

## Modeling Notebook

The file `sentiment_return_modeling.ipynb` is the analysis part of the project.

It starts from the saved sentiment dataset and builds the modeling workflow on top of it.

### What the notebook does

The notebook:

1. loads the sentiment dataset
2. converts FinBERT labels into numeric form
3. groups observations by ticker
4. aggregates headline sentiment over weekly windows
5. engineers sentiment-based and return-based features
6. studies feature correlation
7. drops some highly redundant features
8. creates return-based classes
9. trains several classification models
10. examines model outputs such as feature importance and partial dependence

### Why this step exists

Single headlines are often noisy.

The notebook moves from individual headline observations to a more stable ticker-level and week-level representation of sentiment. That makes it possible to ask whether broader sentiment patterns are related to future return behavior.

## Feature Engineering

The notebook creates weekly features from the underlying news data.

Examples of the kinds of information used include:

- counts of positive, negative, and neutral headlines
- average sentiment
- weighted sentiment
- distribution-related sentiment measures
- aggregated return behavior over the same period

The point of this step is to summarize the overall news environment around a ticker rather than treat every headline as an isolated event.

## Return Target Construction

The project does not directly predict exact future returns.

Instead, it creates return categories such as:

- strong sell
- sell
- neutral
- buy
- strong buy

This turns the problem into a multi-class classification task and gives the models a clearer target than raw return values.

## Models Used

The notebook compares multiple models on the engineered feature set.

### SVM with RBF kernel

Used as a nonlinear classifier on scaled features.

### Random Forest

Used as a tree-based ensemble model that can also provide feature importance.

### XGBoost

Used as a stronger boosting-based model for tabular classification.

These models are used to compare how well the engineered sentiment features align with return-based classes.

## Setup

Create and activate a virtual environment, then install the dependencies.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## How to Run

## 1. Build the sentiment dataset

Default run:

```powershell
python sentiment_data_pipeline.py
```

### Run on a smaller ticker list

```powershell
python sentiment_data_pipeline.py --tickers AAPL,MSFT,NVDA,AMZN,META
```

### Run with a custom output file

```powershell
python sentiment_data_pipeline.py --output-file my_sentiment_output.xlsx
```

### Run from a local headline file

The script also supports a local input mode.

The input file must contain:

- `Ticker`
- `Date`
- `Time`
- `Headline`

Example:

```powershell
python sentiment_data_pipeline.py --input-file my_headlines.xlsx --output-file test_output.xlsx
```

## 2. Run the modeling notebook

Open:

`sentiment_return_modeling.ipynb`

Then run the cells in sequence.

The notebook starts from the saved sentiment dataset and builds the modeling workflow on top of it.

## Command Line Options

The data pipeline currently supports:

- `--target-date`
  earliest article date to keep, in `YYYY-MM-DD` format

- `--output-file`
  output Excel filename

- `--max-tickers`
  optional cap on the number of tickers

- `--tickers`
  comma-separated list of tickers for smaller or targeted runs

- `--input-file`
  local CSV or Excel file with `Ticker`, `Date`, `Time`, and `Headline` columns

## Why the Repository Is Organized This Way

The repository is intentionally split into:

- a script for data creation
- a notebook for analysis and modeling

This keeps the project easier to explain:

- `sentiment_data_pipeline.py` shows how the dataset was built
- `sentiment_return_modeling.ipynb` shows how the relationship between sentiment and returns was analyzed

## Summary

This project takes financial headlines, converts them into sentiment signals using FinBERT and VADER, aligns those signals with stock price data, and studies whether the resulting features relate to short-term return behavior.

In short, the repository goes from:

- headlines
- to sentiment
- to features
- to return-based modeling
