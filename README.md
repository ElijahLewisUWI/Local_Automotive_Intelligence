# Local Automotive Intelligence

How much of a dealership’s search visibility comes from a single brand?

I used 51 weeks of Google Trends data for Trinidad and Tobago to compare 31 vehicle brands across seven dealerships. Each portfolio consists of the retail brands assigned to that dealership in November 2026.

[Analysis notebook](Search_Analysis.ipynb) · [Methodology](Methodology.pdf) · [Source workbook](data/TT_vehicle_search_dataset_2026-11-26.xlsx)

![Full-period share of the search index by dealership, alongside the change in average weekly share between the first and last 13 weeks](docs/portfolio-comparison.png)

Southern Sales & Service ranked fourth over the full period and recorded the largest gain in average weekly share, up 2.11 percentage points. Kia, Mazda and Audi accounted for 93.7% of its score. The methodology explains why Southern moved to second when I removed each portfolio’s leading brand.

A Toyota search could come from someone looking for a replacement part, comparing grey market imports or reading about a recall. The rankings describe interest in the brands. They cannot tell us which dealership someone visited or where they bought a vehicle.

## Run the dashboard

From the repository root in a Python 3.13 environment, run

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app reads the seven CSV files in [data/processed](data/processed). All seven dealerships appear on first load.

## Reproduce the analysis

```sh
python -m pip install -r requirements-notebook.txt
python -m jupyterlab Search_Analysis.ipynb
```

Run the notebook from the first cell to the last. The final cell writes the CSV files used by Streamlit. The workbook contains the original Google Trends queries, the readings by batch and the sources for the dealer assignments. The data cover week starts from 30 November 2025 to 15 November 2026.

## Streamlit Community Cloud

Choose `app.py` as the entry point and Python 3.13 under Advanced settings. Keep `.streamlit/config.toml` in the repository root for the dark theme. The app uses a fixed dataset and needs no API keys.
