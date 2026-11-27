"""F004 Compatibility: chay 6 ca dai dien tren 3 trinh duyet.

Chay tu project3: python run_all.py nonfunctional F004
Quick: TC 001, 002, 009, 013, 023, 025; tong cong 18 luot.
Dat bien moi truong F004_NF_MODE=full de chay tat ca 28 ca, tong 84 luot.
Ket qua: results/F004_compatibility_<quick|full>_<run>.csv.
"""
import csv
import os
import sys
import unittest
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from selenium.webdriver.common.by import By

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

import config  # noqa: E402
from common.base_test import create_driver  # noqa: E402
from common.data_reader import parse_value, read_data  # noqa: E402
from level1 import test_F004_create_quiz as quiz  # noqa: E402

BROWSERS = ("chrome", "edge", "firefox")
QUICK_CASE_IDS = (
    "TC-004-001",  # Name, Description, Display description, Save and display.
    "TC-004-002",  # Save and return; confirm the newly created quiz.
    "TC-004-009",  # Name exceeds the configured maximum.
    "TC-004-013",  # Valid opening and closing times.
    "TC-004-023",  # Time limit and a valid submission grace period.
    "TC-004-025",  # Reject a zero submission grace period; recheck the Edge case.
)
RESULT_COLUMNS = (
    "browser", "version", "tc_id", "tc_name", "status", "result_url", "error", "time",
)


class NFCreateQuizCompatibility(unittest.TestCase):
    def write_result(self, result_file, record):
        record["time"] = datetime.now().astimezone().isoformat(timespec="seconds")
        if config.TEACHER_PASS:
            record["error"] = record["error"].replace(config.TEACHER_PASS, "[password]")
        record["error"] = record["error"][:1500]
        with result_file.open("a", encoding="utf-8", newline="") as stream:
            csv.DictWriter(stream, fieldnames=RESULT_COLUMNS).writerow(record)
        print(record["browser"], record["tc_id"], record["status"], flush=True)

    def check_case(self, scenario, row, section_number, course_url):
        before_ids = set()
        if row["expected_at"] == "course_quiz_links":
            scenario.open(course_url)
            scenario.course_section()
            before_ids = {module for module, _ in scenario.course_quizzes()}

        scenario.open_new_quiz(section_number)
        quiz_name = parse_value(row["quiz_name"])
        scenario.enter_text("id_name", quiz_name)
        if row.get("description"):
            scenario.set_editor("id_introeditor", parse_value(row["description"]))
        scenario.set_checkbox(By.ID, "id_showdescription", row.get("display_description", ""))
        has_timing = any(
            row.get(key) for key in ("open_quiz", "close_quiz", "limit_enabled", "expiry")
        )
        captured = scenario.enter_timing(row) if has_timing else None
        scenario.click(By.ID, quiz.BUTTONS[row["button"]])
        scenario.verify_submission(row, quiz_name, captured, before_ids)

        if row["tc_id"] == "TC-004-001":
            cmid = parse_qs(urlsplit(scenario.driver.current_url).query)["id"][0]
            scenario.open_settings(cmid)
            self.assertEqual(scenario.field_value("id_name"), quiz_name)
            self.assertTrue(scenario.driver.find_element(By.ID, "id_showdescription").is_selected())
            description = scenario.driver.find_element(By.ID, "id_introeditor").get_property("value")
            self.assertIn(row["description"], description, "Description trong Settings")

    def test_create_quiz_on_browsers(self):
        mode = os.environ.get("F004_NF_MODE", "quick").strip().lower()
        if mode not in ("quick", "full"):
            raise ValueError("F004_NF_MODE phai la quick hoac full.")
        rows = read_data(quiz.DATA_FILE)
        if not rows:
            self.skipTest("Khong co testcase dang bat trong CSV Level 1.")
        if mode == "quick":
            by_id = {row["tc_id"]: row for row in rows}
            missing = [tc_id for tc_id in QUICK_CASE_IDS if tc_id not in by_id]
            if missing:
                raise ValueError(
                    f"{quiz.DATA_FILE}: thieu testcase cho che do quick: {', '.join(missing)}. "
                    "Su dung CSV Level 1 co du 28 testcase."
                )
            rows = [by_id[tc_id] for tc_id in QUICK_CASE_IDS]

        run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:6]
        folder = Path(PROJECT_ROOT) / "results"
        folder.mkdir(parents=True, exist_ok=True)
        result_file = folder / f"F004_compatibility_{mode}_{run_id}.csv"
        with result_file.open("w", encoding="utf-8-sig", newline="") as stream:
            csv.DictWriter(stream, fieldnames=RESULT_COLUMNS).writeheader()
        print(
            f"F004 Compatibility [{mode}]: {len(rows)} testcase x {len(BROWSERS)} browsers "
            f"= {len(rows) * len(BROWSERS)} luot",
            flush=True,
        )

        for browser in BROWSERS:
            driver = None
            ready = False
            records = [
                dict(
                    browser=browser,
                    version="",
                    tc_id=row["tc_id"],
                    tc_name=row["tc_name"],
                    status="BLOCKED",
                    result_url="",
                    error="",
                    time="",
                )
                for row in rows
            ]
            try:
                with self.subTest(browser=browser, phase="setup"):
                    try:
                        driver = create_driver(browser)
                        for record in records:
                            record["version"] = driver.capabilities.get("browserVersion", "")
                        scenario = quiz.TestCreateQuiz("test_create_quiz")
                        scenario.driver = driver
                        scenario.login(config.TEACHER_USER, config.TEACHER_PASS)
                        course_url = f"{quiz.COURSE_PATH}?id={config.COURSE_ID_SHARED}"
                        scenario.open(course_url)
                        section = scenario.course_section()
                        number = (
                            section.get_dom_attribute("data-number")
                            or (section.get_dom_attribute("id") or "").removeprefix("section-")
                        )
                        self.assertTrue(number.isdigit(), "Khong doc duoc so thu tu section Quiz Test")
                        ready = True
                    except Exception as exc:
                        for record in records:
                            record["error"] = f"{type(exc).__name__}: {exc}"
                            self.write_result(result_file, record)
                        raise
                if not ready:
                    continue

                for row, record in zip(rows, records):
                    with self.subTest(browser=browser, tc_id=row["tc_id"]):
                        print("Running", row["tc_id"], "-", browser, flush=True)
                        record["status"] = "ERROR"
                        try:
                            self.check_case(scenario, row, number, course_url)
                            record["status"] = "PASS"
                        except AssertionError as exc:
                            record["status"] = "FAIL"
                            record["error"] = f"AssertionError: {exc}"
                            raise
                        except Exception as exc:
                            record["error"] = f"{type(exc).__name__}: {exc}"
                            raise
                        finally:
                            record["result_url"] = driver.current_url
                            self.write_result(result_file, record)
            finally:
                if driver is not None:
                    with self.subTest(browser=browser, phase="cleanup"):
                        driver.quit()
        print("Results:", result_file, flush=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
