"""F005 Create Forum: 39 data-driven Project 2 cases.

Level 1 keeps locators here. Level 2 imports ForumFlow but supplies URLs and
locators from its CSV files. Run from project3 with:
python level1/test_F005_create_forum.py
"""

import os
import sys
import unittest
from decimal import Decimal
from uuid import uuid4

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402
from common.data_reader import data_path, parse_value, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F005_create_forum.csv")


def loc(by, value, kind):
    return {"by": by, "value": value, "type": kind}


# Order follows form dependencies: type, grading and completion controls first.
LEVEL1_LOCATORS = {
    "forum_name": loc(By.ID, "id_name", "text"),
    "forum_type": loc(By.ID, "id_type", "select"),
    "description": loc(By.ID, "id_introeditor", "editor"),
    "display_description": loc(By.ID, "id_showdescription", "checkbox"),
    "due_date": loc(By.ID, "duedate", "date"),
    "cut_off_date": loc(By.ID, "cutoffdate", "date"),
    "due_date_enabled": loc(By.ID, "id_duedate_enabled", "component"),
    "due_date_day": loc(By.ID, "id_duedate_day", "component"),
    "due_date_month": loc(By.ID, "id_duedate_month", "component"),
    "due_date_year": loc(By.ID, "id_duedate_year", "component"),
    "due_date_hour": loc(By.ID, "id_duedate_hour", "component"),
    "due_date_minute": loc(By.ID, "id_duedate_minute", "component"),
    "cut_off_date_enabled": loc(By.ID, "id_cutoffdate_enabled", "component"),
    "cut_off_date_day": loc(By.ID, "id_cutoffdate_day", "component"),
    "cut_off_date_month": loc(By.ID, "id_cutoffdate_month", "component"),
    "cut_off_date_year": loc(By.ID, "id_cutoffdate_year", "component"),
    "cut_off_date_hour": loc(By.ID, "id_cutoffdate_hour", "component"),
    "cut_off_date_minute": loc(By.ID, "id_cutoffdate_minute", "component"),
    "max_attachments": loc(By.ID, "id_maxattachments", "select"),
    "max_attachment_size": loc(By.ID, "id_maxbytes", "select"),
    "display_word_count": loc(By.ID, "id_displaywordcount", "select"),
    "subscription": loc(By.ID, "id_forcesubscribe", "select"),
    "read_tracking": loc(By.ID, "id_trackingtype", "select"),
    "lock_discussions_after": loc(By.ID, "id_lockdiscussionafter", "select"),
    "block_period": loc(By.ID, "id_blockperiod", "select"),
    "post_threshold": loc(By.ID, "id_blockafter", "text"),
    "warning_threshold": loc(By.ID, "id_warnafter", "text"),
    "group_mode": loc(By.ID, "id_groupmode", "select"),
    "id_number": loc(By.ID, "id_cmidnumber", "text"),
    "availability": loc(By.ID, "id_visible", "select"),
    "grade_type": loc(By.CSS_SELECTOR, "select[name='grade_forum[modgrade_type]']", "select"),
    "maximum_grade": loc(By.CSS_SELECTOR, "input[name='grade_forum[modgrade_point]']", "text"),
    "grade_to_pass": loc(By.ID, "id_gradepass_forum", "text"),
    "completion_mode": loc(By.CSS_SELECTOR, "input[name='completion'][value='2']", "radio"),
    "require_posts_enabled": loc(By.CSS_SELECTOR, "input[id^='id_completionpostsenabled']", "checkbox"),
    "require_posts": loc(By.CSS_SELECTOR, "input[id^='id_completionposts']:not([type='checkbox'])", "text"),
    "save_return": loc(By.ID, "id_submitbutton2", "button"),
    "save_display": loc(By.ID, "id_submitbutton", "button"),
    "cancel": loc(By.ID, "id_cancel", "button"),
    "error_name": loc(By.ID, "id_error_name", "error"),
    "error_cut_off_date": loc(By.ID, "id_error_cutoffdate", "error"),
    "error_post_threshold": loc(By.ID, "id_error_blockafter", "error"),
    "error_forum_type": loc(By.ID, "id_error_type", "error"),
    "error_id_number": loc(By.ID, "id_error_cmidnumber", "error"),
    "error_grade_to_pass": loc(By.ID, "id_error_gradepass_forum", "error"),
    "forum_links": loc(By.CSS_SELECTOR, "a[href*='/mod/forum/view.php']", "links"),
    "settings_tab": loc(By.CSS_SELECTOR, "a[href*='/course/modedit.php?update=']", "link"),
    "edit_mode": loc(By.CSS_SELECTOR, "[data-action='enable-editing'], a[href*='edit=on']", "links"),
    "add_activity": loc(By.CSS_SELECTOR, ".activity-add, [data-action='add-activity']", "links"),
}
FIELD_ORDER = tuple(k for k, v in LEVEL1_LOCATORS.items()
                    if v["type"] in {"text", "select", "checkbox", "date", "editor", "radio"})


class ForumFlow:
    """The same data-driven flow with per-level URL and locator providers."""

    def setUp(self):
        self.driver = create_driver()
        try:
            for _ in range(3):
                try:
                    self.login(self.USERNAME, self.PASSWORD)
                    if "/login/" not in self.driver.current_url:
                        return
                except StaleElementReferenceException:
                    continue
            self.fail("Moodle login failed after three attempts")
        except Exception:
            self.driver.quit()
            raise

    def _open_form(self, row):
        raise NotImplementedError

    def _open_course(self, row):
        raise NotImplementedError

    def _value(self, raw):
        if raw == "{EMPTY}":
            return ""
        return parse_value((raw or "").replace("{RUN}", self.run_token))

    def _element(self, key):
        item = self.locators[key]
        return self.driver.find_element(item["by"], item["value"])

    def _elements(self, key):
        item = self.locators[key]
        return self.driver.find_elements(item["by"], item["value"])

    def _select(self, element, value):
        options = Select(element).options
        matches = [o for o in options if (o.get_attribute("textContent") or "").strip() == value or o.get_attribute("value") == value]
        self.assertTrue(matches, "Select option unavailable: %s" % value)
        self.driver.execute_script(
            "arguments[0].value=arguments[1];"
            "arguments[0].dispatchEvent(new Event('change',{bubbles:true}));",
            element, matches[0].get_attribute("value"),
        )

    def _set_date(self, key, value):
        enabled = self._elements(key + "_enabled")
        if value.lower() == "off":
            if enabled and enabled[0].is_selected():
                self.driver.execute_script("arguments[0].click()", enabled[0])
            return
        if enabled and not enabled[0].is_selected():
            self.driver.execute_script("arguments[0].click()", enabled[0])
        day, month, year = value.split(" ")[0].split("/")
        hour, minute = value.split(" ")[1].split(":")
        for part, chosen in zip(("day", "month", "year", "hour", "minute"),
                                (str(int(day)), str(int(month)), year,
                                 str(int(hour)), str(int(minute)))):
            self._select(self._element(key + "_" + part), chosen)

    def _fill(self, row):
        for key in self.field_order:
            raw = row.get(key, "")
            if raw in ("", None):
                continue
            value = self._value(raw)
            item = self.locators[key]
            kind = item["type"]
            if kind == "date":
                self._set_date(key, value)
            elif kind == "editor":
                self.set_editor(item["value"], value)
            else:
                element = self._element(key)
                if kind == "text":
                    if element.is_displayed() and element.is_enabled():
                        element.clear()
                        if value:
                            element.send_keys(value)
                    else:
                        self.driver.execute_script(
                            "arguments[0].value=arguments[1];"
                            "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));"
                            "arguments[0].dispatchEvent(new Event('change',{bubbles:true}));",
                            element, value,
                        )
                elif kind == "select":
                    self._select(element, value)
                elif kind == "checkbox":
                    want = value.lower() in ("yes", "true", "1")
                    if element.is_selected() != want:
                        self.driver.execute_script("arguments[0].click()", element)
                elif kind == "radio" and value.lower() in ("yes", "true", "1"):
                    self.driver.execute_script("arguments[0].click()", element)

    def _click(self, row):
        key = row.get("button", "save_return")
        self.assertIn(key, ("save_return", "save_display", "cancel"))
        before = self.driver.current_url
        self.driver.execute_script("arguments[0].click()", self._element(key))
        WebDriverWait(self.driver, 20).until(
            lambda driver: driver.current_url != before or any(
                element.text.strip()
                for element in driver.find_elements(By.CSS_SELECTOR, "[id^='id_error_']")
            )
        )

    def _expected(self, row):
        return self._value(row["expected_result"]).replace(
            "{NAME}", self._value(row.get("forum_name", ""))
        )

    def _open_settings(self, row):
        if not self._elements("settings_tab"):
            name = self._value(row["forum_name"])
            matches = [a for a in self._elements("forum_links")
                       if name in (a.get_attribute("textContent") or "")]
            self.assertTrue(matches, "[%s] Forum link missing" % row["tc_id"])
            self.driver.execute_script("arguments[0].click()", matches[-1])
        self.driver.execute_script("arguments[0].click()", self._element("settings_tab"))

    def _verify_fields(self, row):
        names = [x.strip() for x in row.get("verify_fields", "").split("|") if x.strip()]
        if not names:
            return
        self._open_settings(row)
        for key in names:
            item = self.locators[key]
            expected = self._value(row[key])
            if item["type"] == "date":
                day, month, year = expected.split(" ")[0].split("/")
                hour, minute = expected.split(" ")[1].split(":")
                values = (str(int(day)), str(int(month)), year,
                          str(int(hour)), str(int(minute)))
                for part, wanted in zip(("day", "month", "year", "hour", "minute"), values):
                    actual = self._element(key + "_" + part).get_attribute("value")
                    self.assertEqual(wanted, actual, "[%s] %s/%s" % (row["tc_id"], key, part))
            else:
                element = self._element(key)
                if item["type"] == "select":
                    selected = Select(element).first_selected_option
                    actual = ((selected.get_attribute("textContent") or "").strip(), selected.get_attribute("value"))
                    self.assertIn(expected, actual, "[%s] %s" % (row["tc_id"], key))
                elif item["type"] in ("checkbox", "radio"):
                    self.assertEqual(expected.lower() in ("yes", "true", "1"),
                                     element.is_selected(), "[%s] %s" % (row["tc_id"], key))
                elif item["type"] == "editor":
                    self.assertIn(expected, element.get_attribute("value") or "")
                elif key in ("grade_to_pass", "maximum_grade"):
                    self.assertEqual(Decimal(expected), Decimal(element.get_attribute("value")),
                                     "[%s] %s" % (row["tc_id"], key))
                else:
                    self.assertEqual(expected, element.get_attribute("value"),
                                     "[%s] %s" % (row["tc_id"], key))

    def _verify_created(self, row):
        expected = self._expected(row)
        self.assertTrue(expected, "[%s] expected_result is empty" % row["tc_id"])
        self.assertIn(expected, self.page_text(), "[%s] expected text missing" % row["tc_id"])
        self._verify_fields(row)

    def _verify_error(self, row):
        text = self._element(row["error_key"]).text
        self.assertIn(self._expected(row), text, "[%s] validation error" % row["tc_id"])
        self.assertTrue(self._element("forum_name").is_displayed())

    def _ensure_authenticated(self, username, password, already_tried=False):
        if not already_tried or "/login/" in self.driver.current_url:
            self.login(username, password)
        if "/login/" in self.driver.current_url:
            self.login(username, password)
        self.assertNotIn("/login/", self.driver.current_url, "Moodle login failed")

    def _switch_role(self, role):
        if self.current_role == role:
            return
        self.driver.delete_all_cookies()
        if role == "student":
            password = os.environ.get("F005_STUDENT_PASS", "")
            if not password:
                raise AssertionError("Set F005_STUDENT_PASS for TC-035 and TC-039")
            username = os.environ.get("F005_STUDENT_USER", "shared_student")
        else:
            username, password = config.TEACHER_USER, config.TEACHER_PASS
        self._ensure_authenticated(username, password)
        self.current_role = role

    def run_case(self, row):
        assertion = row["assertion"]
        if assertion == "student_denied":
            self._switch_role("student")
            self._open_course(row)
            for key in self._expected(row).split("|"):
                self.assertFalse(any(e.is_displayed() for e in self._elements(key)),
                                 "[%s] Student sees %s" % (row["tc_id"], key))
            self._open_form(row)
            self.assertFalse(self._elements("forum_name"),
                             "[%s] Student can access Add Forum directly" % row["tc_id"])
            return
        self._switch_role("teacher")
        if assertion == "duplicate":
            first = dict(row)
            first.update(forum_name=row["prereq_name"], expected_result="{NAME}",
                         verify_fields="", assertion="created")
            self._open_form(first)
            self._fill(first)
            self._click(first)
            self._verify_created(first)
        self._open_form(row)
        self._fill(row)
        if assertion == "disabled":
            self.assertFalse(self._element(row["disabled_key"]).is_enabled(),
                             "[%s] control should be disabled" % row["tc_id"])
        self._click(row)
        if assertion in ("created", "disabled", "hidden"):
            self._verify_created(row)
            if assertion == "hidden":
                self._switch_role("student")
                self._open_course(row)
                self.assertNotIn(self._value(row["forum_name"]), self.page_text())
        elif assertion in ("error", "duplicate"):
            self._verify_error(row)
        elif assertion == "cancelled":
            self._open_course(row)
            self.assertNotIn(self._expected(row), self.page_text())
        else:
            raise AssertionError("[%s] Unknown assertion %s" % (row["tc_id"], assertion))


class TestCreateForum(ForumFlow, MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def setUp(self):
        super().setUp()
        self._ensure_authenticated(self.USERNAME, self.PASSWORD, already_tried=True)
        self.locators = LEVEL1_LOCATORS
        self.field_order = FIELD_ORDER
        self.current_role = "teacher"
        self.run_token = uuid4().hex[:10]

    def _open_form(self, row):
        self.open_add_activity_form("forum", config.COURSE_ID_FORUM)

    def _open_course(self, row):
        self.open("/course/view.php?id=%s" % config.COURSE_ID_FORUM)

    def test_create_forum(self):
        rows = read_data(DATA_FILE)
        self.assertEqual(39, len(rows), "F005 CSV must contain 39 cases")
        for row in rows:
            with self.subTest(tc_id=row["tc_id"]):
                try:
                    self.run_case(row)
                except Exception:
                    self.screenshot(row["tc_id"])
                    raise


if __name__ == "__main__":
    unittest.main(verbosity=2)
