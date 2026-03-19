from __future__ import annotations

import argparse
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd
import requests
import yfinance as yf
from bs4 import BeautifulSoup
from tqdm import tqdm
from transformers import BertForSequenceClassification, BertTokenizer, pipeline
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


WIKIPEDIA_SP500_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
FINVIZ_QUOTE_URL = "https://finviz.com/quote.ashx?t="
DEFAULT_OUTPUT = "headlines_sentiment_both_0115.xlsx"
USER_AGENT = "Mozilla/5.0"
TICKERS_TO_REMOVE = {"BRK.B", "BF.B"}


@dataclass
class PipelineConfig:
    target_date: str = "2024-05-31"
    output_file: str = DEFAULT_OUTPUT
    max_tickers: int | None = None
    tickers: list[str] | None = None
    input_file: str | None = None


def load_sentiment_models():
    analyzer = SentimentIntensityAnalyzer()
    tokenizer = BertTokenizer.from_pretrained("yiyanghkust/finbert-tone")
    finbert = BertForSequenceClassification.from_pretrained(
        "yiyanghkust/finbert-tone",
        num_labels=3,
    )
    finbert_pipeline = pipeline(
        "sentiment-analysis",
        model=finbert,
        tokenizer=tokenizer,
    )
    return analyzer, finbert_pipeline


def get_sp500_tickers() -> list[str]:
    response = requests.get(
        WIKIPEDIA_SP500_URL,
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "html.parser")
    table = soup.find("table", {"class": "wikitable"})
    if table is None:
        tables = pd.read_html(response.text)
        for candidate in tables:
            if "Symbol" in candidate.columns:
                return candidate["Symbol"].astype(str).str.strip().tolist()
        raise ValueError("Could not find the S&P 500 table on Wikipedia.")

    tickers = []
    for row in table.find_all("tr")[1:]:
        ticker = row.find_all("td")[0].text.strip()
        tickers.append(ticker)
    return tickers


def filter_tickers(tickers: Iterable[str]) -> list[str]:
    return [ticker for ticker in tickers if ticker not in TICKERS_TO_REMOVE]


def parse_finviz_date(raw_date: str | None, last_date: str | None) -> pd.Timestamp | None:
    if raw_date is None:
        return pd.to_datetime(last_date) if last_date else None

    if raw_date == "Today":
        return pd.Timestamp.today().normalize()

    for fmt in ("%b-%d-%y", "%b %d, %Y"):
        try:
            return pd.to_datetime(raw_date, format=fmt)
        except ValueError:
            continue
    return None


def fetch_news_since_date(tickers: Iterable[str], target_date: str) -> pd.DataFrame:
    target_timestamp = pd.to_datetime(target_date)
    parsed_rows: list[list[str | None]] = []

    for ticker in tqdm(list(tickers), desc="Fetching headlines"):
        news_table = None
        for attempt in range(3):
            req = Request(
                FINVIZ_QUOTE_URL + ticker,
                headers={"user-agent": USER_AGENT},
            )
            try:
                response = urlopen(req, timeout=20)
                soup = BeautifulSoup(response, "html.parser")
                news_table = soup.find("table", {"id": "news-table"})
                break
            except HTTPError as exc:
                if exc.code == 429 and attempt < 2:
                    time.sleep(5 * (attempt + 1))
                    continue
                print(f"Skipping {ticker}: HTTP {exc.code}")
                news_table = None
                break
            except (URLError, TimeoutError) as exc:
                if attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                print(f"Skipping {ticker}: {exc}")
                news_table = None
                break

        time.sleep(0.25)
        if news_table is None:
            continue

        last_seen_date: str | None = None
        for row in news_table.find_all("tr"):
            headline_element = row.find("a")
            date_time_element = row.find("td")
            if not headline_element or not date_time_element:
                continue

            title = headline_element.text.strip()
            date_time_parts = date_time_element.text.strip().split(" ")

            if len(date_time_parts) == 1:
                raw_date = last_seen_date
                raw_time = date_time_parts[0]
            else:
                raw_date = date_time_parts[0]
                raw_time = date_time_parts[1]
                last_seen_date = raw_date

            article_date = parse_finviz_date(raw_date, last_seen_date)
            if article_date is None or article_date < target_timestamp:
                continue

            parsed_rows.append(
                [
                    ticker,
                    article_date.strftime("%Y-%m-%d"),
                    raw_time,
                    title,
                ]
            )

    return pd.DataFrame(parsed_rows, columns=["Ticker", "Date", "Time", "Headline"])


def load_input_headlines(input_file: str) -> pd.DataFrame:
    path = Path(input_file)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")

    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    elif path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(path)
    else:
        raise ValueError("Input file must be a CSV or Excel file.")

    required_columns = {"Ticker", "Date", "Time", "Headline"}
    missing_columns = required_columns - set(df.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Input file is missing required columns: {missing}")

    return df.loc[:, ["Ticker", "Date", "Time", "Headline"]].copy()


def add_price_context(df_news: pd.DataFrame) -> pd.DataFrame:
    df_news = df_news.copy()
    df_news["Date"] = pd.to_datetime(df_news["Date"])
    df_news["Prev Close"] = None
    df_news["Curr Open"] = None
    df_news["Curr Close"] = None
    df_news["Next Open"] = None

    for ticker in tqdm(df_news["Ticker"].unique(), desc="Adding prices"):
        stock_data = yf.Ticker(ticker).history(period="max")
        if stock_data.empty:
            continue

        stock_data = stock_data.reset_index()
        stock_data["Date"] = pd.to_datetime(stock_data["Date"]).dt.tz_localize(None)

        ticker_rows = df_news["Ticker"] == ticker
        for index, row in df_news.loc[ticker_rows].iterrows():
            current_date = row["Date"]
            prev_row = stock_data[stock_data["Date"] < current_date].iloc[-1:]
            curr_row = stock_data[stock_data["Date"] == current_date]
            next_row = stock_data[stock_data["Date"] > current_date].iloc[:1]

            if not prev_row.empty:
                df_news.at[index, "Prev Close"] = prev_row["Close"].values[0]
            if not curr_row.empty:
                df_news.at[index, "Curr Open"] = curr_row["Open"].values[0]
                df_news.at[index, "Curr Close"] = curr_row["Close"].values[0]
            if not next_row.empty:
                df_news.at[index, "Next Open"] = next_row["Open"].values[0]

    return df_news


def clean_headlines(df_news: pd.DataFrame) -> pd.DataFrame:
    cleaned_df = df_news.copy()
    cleaned_df["Headline"] = cleaned_df["Headline"].apply(
        lambda text: re.sub(r"[^a-zA-Z0-9\s]", "", text.lower())
    )
    return cleaned_df


def score_headlines(
    cleaned_df: pd.DataFrame,
    original_df: pd.DataFrame,
    analyzer: SentimentIntensityAnalyzer,
    finbert_pipeline,
) -> pd.DataFrame:
    finbert_scores = []
    for headline in tqdm(cleaned_df["Headline"], desc="Scoring with FinBERT"):
        finbert_scores.append(finbert_pipeline(headline)[0])

    vader_scores = []
    for headline in tqdm(cleaned_df["Headline"], desc="Scoring with VADER"):
        vader_scores.append(analyzer.polarity_scores(headline))

    scored_df = original_df.copy()
    scored_df["sentiment_label"] = [score["label"] for score in finbert_scores]
    scored_df["sentiment_score"] = [score["score"] for score in finbert_scores]
    vader_df = pd.DataFrame(vader_scores, columns=["neg", "neu", "pos", "compound"])
    return pd.concat([scored_df.reset_index(drop=True), vader_df.reset_index(drop=True)], axis=1)


def run_pipeline(config: PipelineConfig) -> Path:
    analyzer, finbert_pipeline = load_sentiment_models()

    if config.input_file:
        df_news = load_input_headlines(config.input_file)
    else:
        if config.tickers:
            tickers = filter_tickers(config.tickers)
        else:
            tickers = filter_tickers(get_sp500_tickers())

        if config.max_tickers is not None:
            tickers = tickers[: config.max_tickers]

        df_news = fetch_news_since_date(tickers, config.target_date)

    df_news = add_price_context(df_news)
    cleaned_df = clean_headlines(df_news)
    final_df = score_headlines(cleaned_df, df_news, analyzer, finbert_pipeline)

    output_path = Path(config.output_file)
    final_df.to_excel(output_path, index=False)
    return output_path


def parse_args() -> PipelineConfig:
    parser = argparse.ArgumentParser(
        description="Build the news sentiment dataset used in the FinBERT return-vs-sentiment project."
    )
    parser.add_argument(
        "--target-date",
        default="2024-05-31",
        help="Earliest article date to keep, in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--output-file",
        default=DEFAULT_OUTPUT,
        help="Path to the Excel file to write.",
    )
    parser.add_argument(
        "--max-tickers",
        type=int,
        default=None,
        help="Optional cap for faster test runs.",
    )
    parser.add_argument(
        "--tickers",
        default=None,
        help="Optional comma-separated ticker list for targeted smoke tests.",
    )
    parser.add_argument(
        "--input-file",
        default=None,
        help="Optional local CSV or Excel file with Ticker, Date, Time, and Headline columns.",
    )
    args = parser.parse_args()
    tickers = None
    if args.tickers:
        tickers = [ticker.strip().upper() for ticker in args.tickers.split(",") if ticker.strip()]
    return PipelineConfig(
        target_date=args.target_date,
        output_file=args.output_file,
        max_tickers=args.max_tickers,
        tickers=tickers,
        input_file=args.input_file,
    )


if __name__ == "__main__":
    config = parse_args()
    output_path = run_pipeline(config)
    print(f"Saved sentiment dataset to {output_path}")
