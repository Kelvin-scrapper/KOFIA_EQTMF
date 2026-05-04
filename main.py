"""
KOFIA_EQTMF main — Stock Market Fund Trends pipeline

Output (relative to KOFIA_EQTMF/):
  output/KOFIA_EQTMF_DATA_YYYYMMDD.xlsx
  output/KOFIA_EQTMF_META_YYYYMMDD.xlsx
  output/KOFIA_EQTMF_YYYYMMDD.ZIP

Usage:
  cd KOFIA_EQTMF
  python main.py
"""

import os
import zipfile
from datetime import date

import openpyxl
import pandas as pd

import scraper
import mapper

OUTPUT_DIR = "output"
DOWNLOADS_DIR = "downloads"
OUTPUT_PREFIX = "KOFIA_EQTMF"


def _datestamp() -> str:
    return date.today().strftime("%Y%m%d")


def _apply_number_format(filepath: str) -> None:
    """Apply comma number format to all numeric cells in data rows."""
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active
    for row in ws.iter_rows(min_row=3, min_col=2):
        for cell in row:
            if isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0.##"
    wb.save(filepath)


def _save_data(df: pd.DataFrame, datestamp: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, f"{OUTPUT_PREFIX}_DATA_{datestamp}.xlsx")
    df.to_excel(filepath, index=False, header=False)
    _apply_number_format(filepath)
    print(f"[main] DATA saved: {filepath}")
    return filepath


def _save_metadata(datestamp: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, f"{OUTPUT_PREFIX}_META_{datestamp}.xlsx")
    pd.DataFrame(mapper.build_metadata_rows()).to_excel(filepath, index=False)
    print(f"[main] META saved: {filepath}")
    return filepath


def _create_zip(data_path: str, meta_path: str, datestamp: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    zip_path = os.path.join(OUTPUT_DIR, f"{OUTPUT_PREFIX}_{datestamp}.ZIP")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(data_path, arcname=os.path.basename(data_path))
        zf.write(meta_path, arcname=os.path.basename(meta_path))
    print(f"[main] ZIP created: {zip_path}")
    return zip_path


def run() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)

    datestamp = _datestamp()

    print("[main] Step 1: Fetching raw data from KOFIA...")
    raw_df = scraper.fetch_data(downloads_dir=DOWNLOADS_DIR)

    print("[main] Step 2: Mapping to output format...")
    out_df = mapper.map_to_output(raw_df)
    data_rows = out_df.shape[0] - 2
    latest = out_df.iloc[-1, 0]
    print(f"[main] Output: {data_rows} data rows, latest period: {latest}")

    print("[main] Step 3: Saving files...")
    data_path = _save_data(out_df, datestamp)
    meta_path = _save_metadata(datestamp)
    _create_zip(data_path, meta_path, datestamp)

    print("[main] Done.")


if __name__ == "__main__":
    run()
