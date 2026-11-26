# F003 - Create Assignment - Nguyen Thi Kim Loan
# Level 2: data, url, locator deu doc tu file csv
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait

import config
from common.base_test import MoodleBaseTest
from common.data_reader import data_path, parse_value, read_data, read_locators
from common.level2_runner import run_row

DATA_FILE = data_path(__file__, "data", "F003_create_assignment_data.csv")
LOCATOR_FILE = data_path(__file__, "data", "F003_create_assignment_locators.csv")


class TestCreateAssignmentLevel2(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS
    locators = read_locators(LOCATOR_FILE)
    row = None

    def login(self, username, password):
        super().login(username, password)
        WebDriverWait(self.driver, 15).until(lambda d: "/login/" not in d.current_url)

    def open(self, path):
        super().open(path)
        loc = self.locators["expand_all"]
        for link in self.driver.find_elements(loc["by"], loc["value"]):
            if link.is_displayed() and link.get_attribute("aria-expanded") == "false":
                link.click()

    def click(self, by, locator):
        el = self.driver.find_element(by, locator)
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        self.driver.execute_script("arguments[0].click();", el)

    def set_checkbox(self, by, locator, value):
        el = self.driver.find_element(by, locator)
        want = value.strip().lower() in ("yes", "y", "1", "true", "x")
        if el.is_selected() != want:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
            self.driver.execute_script("arguments[0].click();", el)

    def check_outcome(self):
        row = self.row
        form_url = row["url"].split("?")[0]
        err = self.locators["error_message"]
        wait = WebDriverWait(self.driver, 15)
        try:
            if row["outcome"] == "error":
                wait.until(lambda d: any(e.text.strip() for e in d.find_elements(err["by"], err["value"])))
            else:
                wait.until(lambda d: form_url not in d.current_url)
        except TimeoutException:
            pass

        if row["outcome"] == "error":
            self.assertIn(form_url, self.driver.current_url, row["tc_id"] + ": assignment van duoc tao")
        else:
            self.assertNotIn(form_url, self.driver.current_url, row["tc_id"] + ": van o lai form")

    # run_row goi ham nay sau khi bam nut
    def verify_expected(self, expected, tc_id=""):
        self.check_outcome()
        text = self.page_text()
        for s in parse_value(expected).split("|"):
            s = s.strip()
            if s.startswith("NOT:"):
                self.assertNotIn(s[4:], text, tc_id)
            elif s:
                self.assertIn(s, text, tc_id)

    def test_create_assignment_level2(self):
        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                self.row = row
                run_row(self, row, self.locators)


if __name__ == "__main__":
    unittest.main(verbosity=2)
