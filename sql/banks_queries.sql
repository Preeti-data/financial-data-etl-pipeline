-- Inspect the complete table.
SELECT * FROM Largest_banks ORDER BY MC_USD_Billion DESC;

-- Average market capitalization in GBP.
SELECT AVG(MC_GBP_Billion) AS Average_GBP_Billion FROM Largest_banks;

-- Top five banks.
SELECT Name FROM Largest_banks ORDER BY MC_USD_Billion DESC LIMIT 5;

-- London, Berlin and New Delhi offices.
SELECT Name, MC_GBP_Billion FROM Largest_banks ORDER BY MC_USD_Billion DESC;
SELECT Name, MC_EUR_Billion FROM Largest_banks ORDER BY MC_USD_Billion DESC;
SELECT Name, MC_INR_Billion FROM Largest_banks ORDER BY MC_USD_Billion DESC;
