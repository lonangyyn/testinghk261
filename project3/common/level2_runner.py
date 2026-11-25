"""Level 2: script KHONG ghi cung URL hay ID cua element.
Moi thu lay tu 2 file:
  - xxx_locators.csv : name,by,value,type   (type = text | password | select | checkbox | date | editor | button)
  - xxx_data.csv     : tc_id,tc_name,url,<ten cac locator...>,click,expected_result

Cach chay 1 dong data:
  1. mo row["url"]
  2. voi moi cot co ten trung voi 1 locator -> dien gia tri theo type cua locator
     (o trong = bo qua, {EMPTY} = xoa trang o do)
  3. bam nut co ten o cot "click"
  4. kiem tra text o cot "expected_result"
"""
from common.data_reader import parse_value

SKIP_COLUMNS = ("tc_id", "tc_name", "url", "click", "expected_result")


def run_row(test, row, locators):
    test.open(row["url"])

    for column, raw in row.items():
        if column in SKIP_COLUMNS or column not in locators:
            continue
        if raw is None or raw == "":
            continue
        value = "" if raw == "{EMPTY}" else parse_value(raw)
        loc = locators[column]
        kind = loc["type"]

        if kind == "text":
            test.type_text(loc["by"], loc["value"], value)
        elif kind == "password":
            test.type_password(loc["by"], loc["value"], value)
        elif kind == "select":
            test.select_by_text(loc["by"], loc["value"], value)
        elif kind == "checkbox":
            test.set_checkbox(loc["by"], loc["value"], value)
        elif kind == "date":
            # voi type date, cot value cua locator la prefix, vd "duedate"
            test.set_date(loc["value"], value)
        elif kind == "editor":
            test.set_editor(loc["value"], value)

    button = locators[row["click"]]
    test.click(button["by"], button["value"])
    test.verify_expected(row["expected_result"], row["tc_id"])
