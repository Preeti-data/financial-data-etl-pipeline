import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src import banks_project as banks
from src import etl_project_gdp as gdp


class TestETL(unittest.TestCase):
    def test_currency_conversion_and_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            rates = Path(directory) / "rates.csv"
            rates.write_text("Currency,Rate\nGBP,0.8\nEUR,0.9\nINR,80\n")
            df = pd.DataFrame({"Name": ["Example Bank"], "MC_USD_Billion": [12.34]})
            result = banks.transform(df, rates)
            self.assertEqual(result.loc[0, "MC_GBP_Billion"], 9.87)
            self.assertEqual(result.loc[0, "MC_EUR_Billion"], 11.11)
            self.assertEqual(result.loc[0, "MC_INR_Billion"], 987.2)
            csv = Path(directory) / "banks.csv"
            banks.load_to_csv(result, csv)
            self.assertEqual(len(pd.read_csv(csv)), 1)
            with sqlite3.connect(":memory:") as connection:
                banks.load_to_db(result, connection)
                banks.load_to_db(result, connection)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM Largest_banks").fetchone()[0], 1)

    def test_gdp_conversion_and_loading(self):
        raw = pd.DataFrame({"Country": ["Example A", "Example B", "Missing"],
                            "GDP_USD_millions": ["100,010", "12,345", "—"]})
        result = gdp.transform(raw)
        self.assertEqual(result["GDP_USD_billion"].tolist(), [100.01, 12.34])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "gdp.json"
            gdp.load_to_json(result, path)
            self.assertEqual(len(pd.read_json(path)), 2)
        with sqlite3.connect(":memory:") as connection:
            gdp.load_to_db(result, connection)
            rows = connection.execute("SELECT Country FROM Countries_by_GDP "
                                      "WHERE GDP_USD_billion > 100").fetchall()
            self.assertEqual(rows, [("Example A",)])


if __name__ == "__main__":
    unittest.main()
