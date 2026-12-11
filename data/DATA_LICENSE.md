# Data credit and license

The lab downloads **"Air Quality Index for Indian Cities 2015–2023"**
(Zenodo record 11146316, published May 2024 by Sarath Guttikunda, with data
curators Sai Krishna Dammalapati, Zeel B. Patel and Nipun Batra). It is curated
from the Central Pollution Control Board's (CPCB) daily AQI bulletins.

- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Changes made here:** columns renamed to one fixed schema, dates converted to
  ISO format, pollutant codes standardised, duplicate and unusable rows dropped
  (see `data/prepare_aqi_data.py`).
- The raw and cleaned CSVs are **not** committed to this repo; the load script
  downloads them.

`tests/fixtures/sample_raw_bulletins.csv` is **synthetic** test data made by
`tests/fixtures/make_fixture.py`. It is not real CPCB data.
