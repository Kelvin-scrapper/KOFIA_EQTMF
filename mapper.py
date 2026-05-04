"""
KOFIA EQTMF Mapper
Dataset : 주식시장 자금 동향 (Stock Market Fund Trends)
Frequency: Daily (business days), start 1998-06-18

Raw file layout (xlsx downloaded from KOFIA FreeSIS):
  Row 0 : title  e.g. "주식시장 자금 동향"
  Row 1 : unit   "[단위 :백만원]"  (KRW millions; col 6 is %)
  Row 2 : column headers in Korean
            col 0 = "구 분" (date)
            col 1 = 투자자예탁금 (장내파생상품 거래예수금 제외)
            col 2 = 장내파생상품 거래 예수금
            col 3 = 대고객 환매 조건부 채권(RP) 매도잔고
            col 4 = 위탁매매 미수금
            col 5 = 위탁매매 미수금 대비 실제 반대매매금액
            col 6 = 미수금 대비 반대매매비중(%)
  Row 3+: data rows (newest date first)
            col 0 = date string "YYYY/MM/DD"
            col 1-6 = numeric values (comma-formatted strings or "-")

Output format (AfricaAI 2-header-row):
  Row 0 : codes        (None in col 0, series codes in cols 1-6)
  Row 1 : descriptions (None in col 0, English descriptions in cols 1-6)
  Row 2+: data         (YYYY-MM-DD in col 0, float values in cols 1-6, ascending)
"""

import pandas as pd

COLUMN_HEADERS = {
    "codes": [
        None,
        "KOR.EQTMF.ID.B",
        "KOR.EQTMF.IDETD.B",
        "KOR.EQTMF.SBRP.B",
        "KOR.EQTMF.BR.B",
        "KOR.EQTMF.LABR.B",
        "KOR.EQTMF.LAR.B",
    ],
    "descriptions": [
        None,
        "Stock Market Funding: Investor Deposits (excluding deposits for exchange-traded derivatives)",
        "Stock Market Funding: Investor Deposits for Exchange-Traded Derivatives",
        "Stock Market Funding: Sales Balance of RP",
        "Stock Market Funding: Brokerage Receivables",
        "Stock Market Funding: Liquidated Amount Rel. to Brokerage Receivables",
        "Stock Market Funding: Liquidated Amount to Receivables Ratio",
    ],
}


def parse_period(val) -> str:
    """Convert YYYY/MM/DD date string from KOFIA → YYYY-MM-DD."""
    if isinstance(val, str):
        return val.replace("/", "-")
    try:
        return pd.Timestamp(val).strftime("%Y-%m-%d")
    except Exception:
        return str(val)


def parse_value(raw) -> float | str:
    """Convert a raw cell value to float, or 'N.A' if missing/dash."""
    if raw is None:
        return "N.A"
    s = str(raw).strip()
    if s in ("-", "", "nan", "N/A"):
        return "N.A"
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return "N.A"


def map_to_output(raw_df: pd.DataFrame) -> pd.DataFrame:
    """
    Transform the raw KOFIA DataFrame into AfricaAI 2-header-row format.

    raw_df  : pd.DataFrame(header=None) as returned by scraper.fetch_data()
    returns : pd.DataFrame with:
                row 0 = codes
                row 1 = descriptions
                row 2+ = daily data rows (ascending date order)
    """
    # Data rows start at index 3 (rows 0-2 are title/unit/col-headers)
    data = raw_df.iloc[3:].copy().reset_index(drop=True)

    rows = []
    for _, row in data.iterrows():
        period = parse_period(row[0])
        if not period or period in ("None", "nan"):
            continue

        values = [parse_value(row[c]) for c in range(1, 7)]
        rows.append([period] + values)

    # Sort ascending by date
    rows.sort(key=lambda r: r[0])

    output_rows = [COLUMN_HEADERS["codes"], COLUMN_HEADERS["descriptions"]] + rows
    return pd.DataFrame(output_rows)


def build_metadata_rows() -> list[dict]:
    """Return list of metadata dicts for the META xlsx file."""
    codes = COLUMN_HEADERS["codes"][1:]
    descs = COLUMN_HEADERS["descriptions"][1:]
    meta = []
    for code, desc in zip(codes, descs):
        meta.append(
            {
                "CODE": code,
                "DESCRIPTION": desc,
                "DATASET": "KOFIA_EQTMF",
                "SOURCE": "Korea Financial Investment Association (KOFIA)",
                "FREQUENCY": "Daily",
                "UNIT": "% " if code.endswith(".LAR.B") else "KRW millions",
                "NEXT_RELEASE_DATE": "",
            }
        )
    return meta
