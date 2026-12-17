# Source files

Put the source files here before running the code. None are included in this repository. Every input is public.

| Folder and file | What it is | Where to get it |
|---|---|---|
| `shiller/ie_data.xls` | Robert Shiller's monthly S&P 500 prices and dividends | https://shillerdata.com/ |
| `worldbank/CMO-Historical-Data-Monthly.xlsx` | World Bank Pink Sheet monthly commodity prices (gold) | Use the March 2, 2021 workbook for the published run. See below for the current-workbook option. |
| `worldbank/gold_monthly_mirror.csv` | Monthly gold prices, used for March 2021 to October 2026 | https://raw.githubusercontent.com/datasets/gold-prices/main/data/monthly.csv, trimmed to end at October 2026 |
| `worldbank/CMO-Pink-Sheet-November-2026.pdf` | World Bank Pink Sheet, November 2026 (gold source check) | https://www.worldbank.org/en/research/commodity-markets |
| `tsp/g-fund-rates-of-return.xls` or `.xlsx` | TSP G Fund annual returns for full validation | Use the workbook described below or the supported legacy HTML-in-XLS export. TSP publishes the reference figures at https://www.tsp.gov/rates-return/. |
| `fred/*.csv` | Treasury yields (GS5, GS10, GS20, GS30, TB3MS) and inflation (CPIAUCSL) from FRED | Run `python code/fetch_fred.py` |

The study runs on these public inputs alone. Shiller's file must have prices through October 2026; dividends after June 2026 are carried forward from the last published value. For a rerun using a newer input vintage, you can obtain a [current World Bank workbook](https://www.worldbank.org/en/research/commodity-markets) with coverage through October 2026. The workbook vintage and price precision can change the results.

## Validation inputs and provenance

The published run is dated December 17, 2026.

- Shiller, World Bank 2021 workbook, November 2026 Pink Sheet and G Fund workbook: the same files used in the November 12 run, with identical SHA-256 hashes.
- Gold after February 2021: the 2021 workbook ends in February 2021. The following 68 months come from the public mirror above. Existing workbook values are retained. The mirror is rounded to whole USD; its 734-month overlap with the workbook agrees within $0.50.
- FRED: the six monthly series were retrieved December 17, 2026. GS20 has no values from January 1987 to September 1993, and GS30 fills that gap. CPIAUCSL has no value for October 2025, and the code fills that one month by interpolation.

The supplied November 2026 Pink Sheet is saved as `worldbank/CMO-Pink-Sheet-November-2026.pdf`. `code/check_gold_sources.py` checks 11 published figures within $1. It requires `pypdf`.

The supplied `tsp/g-fund-rates-of-return.xlsx` contains an `Annual Returns` sheet with years in column A and decimal returns in column B. Its heading cites TSP / Stock Analysis / TSP Folio. Complete 1988-2025 rows are used; the YTD row is excluded. The older HTML-in-XLS export remains supported.

Run `python code/validate.py` to rebuild the backtest, the walk-forward test and the source checks. New reports and input hashes are saved in `data/work/validation/`. Compare the hashes with the [published manifest](../../results/validation.json) to check that you have the same inputs. The mirror CSV is required when using the February 2021-ending workbook. Raw workbooks and PDFs are excluded from Git.

## Source checks, November 22, 2026

These checks were made before the December 17 run and still apply to its inputs.

- Gold: the current World Bank workbook, `CMO-Historical-Data-Monthly.xlsx` (updated November 3, 2026; 587,760 bytes; SHA-256 beginning `3c8d9d8dbb48342f`), runs from January 1960 to October 2026 and lists gold in whole dollars. All 68 months taken from the public mirror, March 2021 to October 2026, match it exactly. The 2021 workbook is kept for January 1972 to February 2021.
- G Fund: the 38 annual returns in the supplied compilation, 1988 to 2025, match the `y` rows of tsp.gov's data file, https://www.tsp.gov/data/getMonthlyReturnsSummary.csv (data through October 31, 2026).
