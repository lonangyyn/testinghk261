"""Doc du lieu test tu file .csv hoac .xlsx

Quy uoc dac biet trong o du lieu (de khoi phai go chuoi dai trong Excel):
    {a*1333}   -> chuoi "a" lap lai 1333 lan
    { *3}      -> 3 dau cach
    {RAND}     -> thay bang so ngau nhien (tranh trung short name / username khi chay lai)
    o trong    -> chuoi rong ""
"""
import csv
import os
import random
import re

from selenium.webdriver.common.by import By


def read_csv(path):
    # utf-8-sig de doc duoc file CSV luu tu Excel (co BOM)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    # bo cac dong trong hoac dong bat dau bang # (dung de tam tat 1 test case)
    return [r for r in rows if r.get("tc_id") and not r["tc_id"].startswith("#")]


def read_excel(path, sheet_name=None):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active
    rows = list(ws.iter_rows(values_only=True))
    header = [str(h).strip() for h in rows[0]]
    data = []
    for row in rows[1:]:
        if row[0] is None or str(row[0]).startswith("#"):
            continue
        data.append({header[i]: ("" if v is None else str(v)) for i, v in enumerate(row)})
    return data


def read_data(path):
    if path.endswith(".xlsx"):
        return read_excel(path)
    return read_csv(path)


def parse_value(value):
    if value is None:
        return ""
    value = value.replace("{RAND}", str(random.randint(10000, 99999)))
    m = re.fullmatch(r"\{(.+)\*(\d+)\}", value)
    if m:
        return m.group(1) * int(m.group(2))
    return value


# ---------- dung cho Level 2 ----------
BY_MAP = {
    "id": By.ID,
    "name": By.NAME,
    "css": By.CSS_SELECTOR,
    "xpath": By.XPATH,
    "link": By.LINK_TEXT,
}


def read_locators(path):
    """File locators.csv gom cac cot: name,by,value,type
    tra ve dict: name -> {"by": By.ID, "value": "id_name", "type": "text"}
    """
    locators = {}
    for row in read_csv_raw(path):
        locators[row["name"]] = {
            "by": BY_MAP[row["by"].strip().lower()],
            "value": row["value"],
            "type": row.get("type", "text").strip().lower(),
        }
    return locators


def read_csv_raw(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if any(r.values())]


def data_path(file_from, *parts):
    """Lay duong dan file data nam canh file test: data_path(__file__, "data", "x.csv")"""
    return os.path.join(os.path.dirname(os.path.abspath(file_from)), *parts)
