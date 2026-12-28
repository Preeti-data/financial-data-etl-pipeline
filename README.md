# Financial Data ETL Pipeline

Two Python ETL projects completed as part of IBM's Python Project for Data Engineering course on Coursera. The aim was to collect financial and economic data from web tables, prepare it for analysis and store it in formats that can be queried with SQL.

## Projects

| Pipeline | Source | Transformation | Output |
| --- | --- | --- | --- |
| Largest banks | Archived Wikipedia table, IBM exchange-rate CSV | Top 10 by market capitalization; USD to GBP, EUR and INR, rounded to two decimals | CSV, SQLite |
| Countries by GDP | Archived Wikipedia table with IMF estimates | GDP from million USD to billion USD; numeric cleaning and ranking | JSON, SQLite |

These are small, historical datasets for learning ETL, not live financial market data. The archived tables and the supplied CSV were checked by running both pipelines. The archived pages provide reproducible source snapshots.

## Workflow

```mermaid
flowchart LR
    A[Archived web tables] --> B[Extract with BeautifulSoup]
    B --> C[Clean and transform with pandas]
    R[Exchange-rate CSV] --> C
    C --> D[CSV or JSON]
    C --> E[SQLite database]
    E --> F[SQL queries]
    B -.-> G[Execution logs]
    C -.-> G
    E -.-> G
```

## Getting started

Python 3.11 or later is recommended.

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/banks_project.py
python src/etl_project_gdp.py
```

An internet connection is required to retrieve the archived pages and exchange rates. If a local copy of the IBM rates is available, place it at `data/raw/exchange_rate.csv` with the columns `Currency` and `Rate`.

To follow each step in a notebook instead, run:

```bash
jupyter lab
```

Open [Banks ETL](notebooks/01_banks_etl.ipynb) or [GDP ETL](notebooks/02_gdp_etl.ipynb) and run the cells in order. The notebooks use the same functions as the scripts.

## Outputs

| File | Description |
| --- | --- |
| `data/processed/Largest_banks_data.csv` | Bank names and market capitalization in USD, GBP, EUR and INR |
| `data/processed/Countries_by_GDP.json` | Country names and GDP in billion USD |
| `database/Banks.db` | SQLite table `Largest_banks` |
| `database/World_Economies.db` | SQLite table `Countries_by_GDP` |
| `logs/code_log.txt` | Bank pipeline execution log |
| `logs/etl_project_log.txt` | GDP pipeline execution log |

The repository includes output snapshots from a successful run: 10 banks and 191 countries (201 records in total), plus the input exchange-rate CSV and SQLite databases. Re-running the scripts regenerates the outputs; run logs remain local. SQL files under [sql/](sql/) contain the reporting queries, including average GBP market capitalization, the top five banks and countries with GDP greater than 100 billion USD.

## Data quality

- Remove whitespace and thousands separators before numerical conversion.
- Exclude missing GDP estimates and the aggregate world row.
- Convert units and currencies consistently; round to two decimal places.
- Check for duplicate entity names and validate exchange rates.
- Replace database tables on rerun rather than appending the same records.

Run the included small offline tests:

```bash
python -m unittest discover -s tests -v
```

## Sources and tools

- [Largest banks — archived Wikipedia, September 2023](https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks)
- [Nominal GDP — archived Wikipedia, September 2023](https://web.archive.org/web/20230902185326/https://en.wikipedia.org/wiki/List_of_countries_by_GDP_%28nominal%29)
- [IBM Skills Network exchange-rate CSV](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/IBMSkillsNetwork-PY0221EN-Coursera/labs/v2/exchange_rate.csv)

Python, Requests, BeautifulSoup, pandas, NumPy, SQLite, SQL, Jupyter.

The HTML table layouts are specific to the archived snapshots. Before switching to current pages, inspect the table structure and verify that the columns still match the expected units.
