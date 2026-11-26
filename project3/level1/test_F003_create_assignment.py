# F003 - Create Assignment - Nguyen Thi Kim Loan
# Level 1
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

import config
from common.base_test import MoodleBaseTest
from common.data_reader import data_path, parse_value, read_data

DATA_FILE = data_path(__file__, "data", "F003_create_assignment.csv")

BUTTONS = {
    "save_return": "id_submitbutton2",
    "save_display": "id_submitbutton",
    "cancel": "id_cancel",
}

FIELDS = [
    ("assignment_name", "text", "id_name"),
    ("description", "editor", "id_introeditor"),
    ("allow_submissions_from", "date", "allowsubmissionsfromdate"),
    ("due_date", "date", "duedate"),
    ("cut_off_date", "date", "cutoffdate"),
    ("grading_due_date", "date", "gradingduedate"),
    ("always_show_description", "checkbox", "id_alwaysshowdescription"),
    ("file_submission", "checkbox", "id_assignsubmission_file_enabled"),
    ("online_text", "checkbox", "id_assignsubmission_onlinetext_enabled"),
    ("max_files", "select", "id_assignsubmission_file_maxfiles"),
    ("submission_drafts", "select", "id_submissiondrafts"),
    ("require_statement", "select", "id_requiresubmissionstatement"),
    ("max_attempts", "select", "id_maxattempts"),
    ("team_submission", "select", "id_teamsubmission"),
    ("notify_graders", "select", "id_sendnotifications"),
    ("notify_late", "select", "id_sendlatenotifications"),
    ("grade_type", "select", "id_grade_modgrade_type"),
    ("max_grade", "text", "id_grade_modgrade_point"),
    ("grade_to_pass", "text", "id_gradepass"),
    ("grading_method", "select", "id_advancedgradingmethod_submissions"),
    ("anonymous", "select", "id_blindmarking"),
    ("hide_grader", "select", "id_hidegrader"),
    ("marking_workflow", "select", "id_markingworkflow"),
]


class TestCreateAssignment(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def login(self, username, password):
        super().login(username, password)
        WebDriverWait(self.driver, 15).until(lambda d: "/login/" not in d.current_url)

    def expand_all(self):
        for link in self.driver.find_elements(By.CSS_SELECTOR, "a.collapseexpand"):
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

    def fill(self, kind, locator, value):
        if kind == "text":
            self.type_text(By.ID, locator, value)
        elif kind == "editor":
            self.set_editor(locator, value)
        elif kind == "date":
            self.set_date(locator, value)
        elif kind == "checkbox":
            self.set_checkbox(By.ID, locator, value)
        elif kind == "select":
            self.select_by_text(By.ID, locator, value)

    def check_outcome(self, row):
        outcome = row["outcome"]
        wait = WebDriverWait(self.driver, 15)
        try:
            if outcome == "error":
                wait.until(lambda d: any(e.text.strip() for e in d.find_elements(
                    By.CSS_SELECTOR, ".invalid-feedback, [id^='id_error_']")))
            else:
                wait.until(lambda d: "modedit.php" not in d.current_url)
        except TimeoutException:
            pass

        url = self.driver.current_url
        if outcome == "error":
            self.assertIn("modedit.php", url, row["tc_id"] + ": assignment van duoc tao")
        else:
            self.assertNotIn("modedit.php", url, row["tc_id"] + ": van o lai form")

    def check_text(self, row):
        text = self.page_text()
        for s in parse_value(row["expected_result"]).split("|"):
            s = s.strip()
            if s.startswith("NOT:"):
                self.assertNotIn(s[4:], text, row["tc_id"])
            elif s:
                self.assertIn(s, text, row["tc_id"])

    def test_create_assignment(self):
        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                self.open_add_activity_form("assign", config.COURSE_ID_SHARED)
                self.expand_all()

                for col, kind, locator in FIELDS:
                    if row[col] or col == "assignment_name":
                        self.fill(kind, locator, parse_value(row[col]))

                self.click(By.ID, BUTTONS[row["button"]])
                self.check_outcome(row)
                self.check_text(row)


if __name__ == "__main__":
    unittest.main(verbosity=2)
