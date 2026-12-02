"""Step 4: zip -> county -> CBSA map.

Sources (Census, public):
- 2020 ZCTA-to-county relationship file: each ZCTA assigned to the county holding its largest land-area overlap.
  https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt
- CBSA delineation, July 2023 (list 1): county -> CBSA.
  https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx
- CBSA delineation, March 2020 (list 1), used only for counties missing from 2023 (Connecticut's pre-2022 counties).
  https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2020/delineation-files/list1_2020.xls
Zip codes are treated as ZCTAs (close but not identical; PO-box-only zips have no ZCTA and map to nothing).
Writes data/processed/zip_cbsa.parquet.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CENSUS = ROOT / "data" / "raw" / "census"


def delineation(path, **kw):
    d = pd.read_excel(path, header=2, dtype=str, **kw).dropna(subset=["FIPS County Code"])
    d["county"] = d["FIPS State Code"] + d["FIPS County Code"]
    return d[["county", "CBSA Code", "CBSA Title"]].rename(columns={"CBSA Code": "cbsa", "CBSA Title": "cbsa_title"})


def main():
    z = pd.read_csv(CENSUS / "zcta_county_2020.txt", sep="|", dtype=str, encoding="utf-8-sig")
    z = z.dropna(subset=["GEOID_ZCTA5_20"])
    z["land"] = pd.to_numeric(z.AREALAND_PART)
    z = z.sort_values("land", ascending=False).drop_duplicates("GEOID_ZCTA5_20")
    z = z.rename(columns={"GEOID_ZCTA5_20": "zip", "GEOID_COUNTY_20": "county", "NAMELSAD_COUNTY_20": "county_name"})[["zip", "county", "county_name"]]
    d23 = delineation(CENSUS / "cbsa_delineation_2023.xlsx")
    d20 = delineation(CENSUS / "cbsa_delineation_2020.xls", engine="xlrd")
    d = pd.concat([d23, d20[~d20.county.isin(d23.county)]])
    out = z.merge(d, on="county", how="left")
    out.to_parquet(ROOT / "data" / "processed" / "zip_cbsa.parquet", index=False)
    print("zips", len(out), "with CBSA", out.cbsa.notna().sum())


if __name__ == "__main__":
    main()
