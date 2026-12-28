from datetime import datetime
from pathlib import Path
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
URL = "https://web.archive.org/web/20230902185326/https://en.wikipedia.org/wiki/List_of_countries_by_GDP_%28nominal%29"
JSON_PATH = ROOT / "data/processed/Countries_by_GDP.json"
DB_PATH = ROOT / "database/World_Economies.db"
LOG_FILE = ROOT / "logs/etl_project_log.txt"
TABLE_NAME = "Countries_by_GDP"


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
    return parse_gdp(soup)


def parse_gdp(soup):
    # Locate the GDP comparison table containing the IMF estimates.
    for table in soup.find_all("table"):
        headers = " ".join(th.get_text(" ", strip=True).lower()
                           for th in table.find_all("th"))
        if "country" in headers and ("imf" in headers or "international monetary fund" in headers):
            break
    else:
        raise ValueError("IMF GDP table not found")

    records = []
    for row in table.find_all("tr"):
        col = row.find_all("td")
        if len(col) < 3:
            continue
        link = col[0].find("a")
        country = link.get_text(strip=True) if link else col[0].get_text(strip=True)
        # Column 2 contains the IMF estimate in million USD on this snapshot.
        value = col[2].get_text(strip=True)
        if not country or country.lower() == "world" or value in ("", "—", "–", "N/A"):
            continue
        records.append({"Country": country, "GDP_USD_millions": value})

    df = pd.DataFrame(records, columns=["Country", "GDP_USD_millions"])
    if df.empty:
        raise ValueError("No GDP records extracted")
    return df


def transform(df):
    df = df.copy()
    gdp = pd.to_numeric(df["GDP_USD_millions"].astype(str).str.replace(",", "", regex=False),
                        errors="coerce")
    df["GDP_USD_billion"] = (gdp / 1000).round(2)
    df = df.dropna(subset=["GDP_USD_billion"])
    df = df[["Country", "GDP_USD_billion"]]
    if df.empty or df["Country"].duplicated().any():
        raise ValueError("GDP data is empty or contains duplicate country names")
    if (df["GDP_USD_billion"] < 0).any():
        raise ValueError("Negative GDP value")
    return df.sort_values("GDP_USD_billion", ascending=False).reset_index(drop=True)


def load_to_json(df, json_path=JSON_PATH):
    Path(json_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_json(json_path, orient="records", indent=4, force_ascii=False)


def load_to_db(df, sql_connection, table_name=TABLE_NAME):
    df.to_sql(table_name, sql_connection, if_exists="replace", index=False)


def run_query(query_statement, sql_connection):
    print(query_statement)
    result = pd.read_sql_query(query_statement, sql_connection)
    print(result.to_string(index=False))
    return result


def main():
    log_progress("Preliminaries complete. Initiating ETL process")
    try:
        df = extract()
        log_progress("Data extraction complete. Initiating transformation process")
        df = transform(df)
        log_progress("Data transformation complete. Initiating loading process")

        load_to_json(df)
        log_progress("Data saved to JSON file")

        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as connection:
            log_progress("SQL connection initiated")
            load_to_db(df, connection)
            log_progress("Data loaded to database as table. Running the query")
            run_query("SELECT * FROM Countries_by_GDP WHERE GDP_USD_billion > 100 "
                      "ORDER BY GDP_USD_billion DESC", connection)
        log_progress("Process complete")
    except Exception as error:
        log_progress(f"ETL failed: {error}")
        raise


if __name__ == "__main__":
    main()
