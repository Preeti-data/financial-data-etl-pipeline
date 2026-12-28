from datetime import datetime
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
URL = "https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks"
RATE_URL = "https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/IBMSkillsNetwork-PY0221EN-Coursera/labs/v2/exchange_rate.csv"
RATE_PATH = ROOT / "data/raw/exchange_rate.csv"
OUTPUT_CSV = ROOT / "data/processed/Largest_banks_data.csv"
DB_PATH = ROOT / "database/Banks.db"
LOG_FILE = ROOT / "logs/code_log.txt"
TABLE_NAME = "Largest_banks"


def log_progress(message):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} : {message}\n")


def extract(url=URL):
    import requests
    from bs4 import BeautifulSoup

    response = requests.get(url, timeout=60)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    return parse_banks(soup)


def parse_banks(soup):
    # Find the market-cap table by its column headings.
    records = []
    for table in soup.find_all("table"):
        headers = " ".join(th.get_text(" ", strip=True).lower()
                           for th in table.find_all("th"))
        if "market cap" in headers and "bank" in headers:
            break
    else:
        raise ValueError("Market capitalization table not found")

    for row in table.find_all("tr"):
        col = row.find_all("td")
        if len(col) < 3:
            continue
        links = col[1].find_all("a", title=True)
        name = links[-1]["title"] if links else col[1].get_text(" ", strip=True)
        # Strip whitespace rather than always removing the final character.
        market_cap = col[2].get_text(strip=True).replace(",", "")
        if market_cap in ("", "—", "–", "N/A"):
            continue
        records.append({"Name": name, "MC_USD_Billion": float(market_cap)})

    df = pd.DataFrame(records, columns=["Name", "MC_USD_Billion"])
    df = df.sort_values("MC_USD_Billion", ascending=False).head(10).reset_index(drop=True)
    if len(df) != 10 or df["Name"].duplicated().any():
        raise ValueError("Expected 10 distinct banks")
    return df


def transform(df, exchange_rate_csv):
    rates = pd.read_csv(exchange_rate_csv)
    exchange_rate = rates.set_index("Currency")["Rate"].to_dict()
    df = df.copy()

    gbp_rate = float(exchange_rate["GBP"])
    eur_rate = float(exchange_rate["EUR"])
    inr_rate = float(exchange_rate["INR"])
    if not all(np.isfinite(rate) and rate > 0 for rate in (gbp_rate, eur_rate, inr_rate)):
        raise ValueError("Exchange rates must be positive and finite")

    df["MC_GBP_Billion"] = [np.round(x * gbp_rate, 2) for x in df["MC_USD_Billion"]]
    df["MC_EUR_Billion"] = [np.round(x * eur_rate, 2) for x in df["MC_USD_Billion"]]
    df["MC_INR_Billion"] = [np.round(x * inr_rate, 2) for x in df["MC_USD_Billion"]]
    return df


def load_to_csv(df, output_csv=OUTPUT_CSV):
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)


def load_to_db(df, sql_connection, table_name=TABLE_NAME):
    df.to_sql(table_name, sql_connection, if_exists="replace", index=False)


def run_queries(query_statement, sql_connection):
    print(query_statement)
    result = pd.read_sql_query(query_statement, sql_connection)
    print(result.to_string(index=False), "\n")
    return result


def main():
    log_progress("Preliminaries complete. Initiating ETL process")
    try:
        df = extract()
        log_progress("Data extraction complete. Initiating transformation process")
        print(df.to_string(index=False))

        # Use the supplied CSV if it has been downloaded locally.
        rates = RATE_PATH if RATE_PATH.exists() else RATE_URL
        df = transform(df, rates)
        log_progress("Data transformation complete. Initiating loading process")

        load_to_csv(df)
        log_progress("Data exported to CSV")

        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as connection:
            log_progress("SQL connection initiated")
            load_to_db(df, connection)
            log_progress("Data inserted to a database as a table. Running queries now")
            for query in (
                "SELECT * FROM Largest_banks ORDER BY MC_USD_Billion DESC",
                "SELECT AVG(MC_GBP_Billion) AS Average_GBP_Billion FROM Largest_banks",
                "SELECT Name FROM Largest_banks ORDER BY MC_USD_Billion DESC LIMIT 5",
                "SELECT Name, MC_GBP_Billion FROM Largest_banks ORDER BY MC_USD_Billion DESC",
                "SELECT Name, MC_EUR_Billion FROM Largest_banks ORDER BY MC_USD_Billion DESC",
                "SELECT Name, MC_INR_Billion FROM Largest_banks ORDER BY MC_USD_Billion DESC",
            ):
                run_queries(query, connection)
        log_progress("All queries completed. Process complete")
    except Exception as error:
        log_progress(f"ETL failed: {error}")
        raise


if __name__ == "__main__":
    main()
