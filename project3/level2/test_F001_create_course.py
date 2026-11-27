"""F001 - Create Course  |  Tester: Doan Thi Huong Lan
Level 2: data-driven + URL va element (locator) cung lay tu file (50 test cases)
  - data/F001_create_course_data.csv
  - data/F001_create_course_locators.csv
Chay:  python level2/test_F001_create_course.py
"""
import os
import random
import re
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium import webdriver  # noqa: E402
from selenium.common.exceptions import ElementClickInterceptedException, WebDriverException  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import Select, WebDriverWait  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402
from common.data_reader import data_path, read_data, read_locators  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F001_create_course_data.csv")
LOCATOR_FILE = data_path(__file__, "data", "F001_create_course_locators.csv")
CHROME_BINARY = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BRAVE_BINARY = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"

CONTROL_COLUMNS = {
    "tc_id", "tc_name", "url", "click", "second_short_name",
    "post_url", "verify_mode", "verify_locator", "expected_result",
}


def build_driver_with_brave_fallback(browser=None):
    chosen = (browser or config.BROWSER).lower()
    if chosen == "chrome" and not os.path.exists(CHROME_BINARY) and os.path.exists(BRAVE_BINARY):
        options = webdriver.ChromeOptions()
        options.binary_location = BRAVE_BINARY
        options.add_argument("--lang=en")
        if config.HEADLESS:
            options.add_argument("--headless=new")
        driver = webdriver.Chrome(options=options)
        driver.set_window_size(1366, 900)
        driver.implicitly_wait(config.IMPLICIT_WAIT)
        return driver
    try:
        return create_driver(browser)
    except WebDriverException:
        if chosen == "chrome" and os.path.exists(BRAVE_BINARY):
            options = webdriver.ChromeOptions()
            options.binary_location = BRAVE_BINARY
            options.add_argument("--lang=en")
            if config.HEADLESS:
                options.add_argument("--headless=new")
            driver = webdriver.Chrome(options=options)
            driver.set_window_size(1366, 900)
            driver.implicitly_wait(config.IMPLICIT_WAIT)
            return driver
        raise


def expand_value(raw):
    if raw is None or raw == "":
        return ""
    if raw == "{EMPTY}":
        return ""
    value = str(raw)
    if "{CHAR1}" in value:
        value = value.replace("{CHAR1}", random.choice("bcdefghjkmnpqrstuvwxy"))
    if "{RAND}" in value:
        value = value.replace("{RAND}", str(random.randint(10000, 99999)))
    value = re.sub(r"\{(.+?)\*(\d+)\}", lambda m: m.group(1) * int(m.group(2)), value)
    return value


def normalize_text(text):
    return " ".join((text or "").replace("\u00a0", " ").replace("\u200e", "").split())


class TestCreateCourseLevel2(MoodleBaseTest):
    USERNAME = config.ADMIN_USER
    PASSWORD = config.ADMIN_PASS
    _preconditions_ready = False
    _protected_ids = {"1", "2"}

    def setUp(self):
        self.driver = build_driver_with_brave_fallback()
        self.login(self.USERNAME, self.PASSWORD)

    def login(self, username, password):
        self.open("/login/index.php")
        self.driver.find_element(By.ID, "username").clear()
        self.driver.find_element(By.ID, "username").send_keys(username)
        self.driver.find_element(By.ID, "password").clear()
        self.driver.find_element(By.ID, "password").send_keys(password)
        self.driver.find_element(By.ID, "loginbtn").click()
        WebDriverWait(self.driver, 25).until(
            lambda d: "/login/index.php" not in d.current_url
            or d.execute_script("return !!document.getElementById('loginerrormessage')")
        )

    def _has_element(self, by, locator):
        self.driver.implicitly_wait(0)
        try:
            return len(self.driver.find_elements(by, locator)) > 0
        finally:
            self.driver.implicitly_wait(config.IMPLICIT_WAIT)

    def _safe_click(self, by, locator):
        el = self.driver.find_element(by, locator)
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        try:
            el.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", el)

    def set_date(self, prefix, value):
        value = (value or "").strip()
        if not value:
            return
        enabled = self.driver.find_elements(By.ID, "id_%s_enabled" % prefix)
        if value.lower() == "off":
            if enabled and enabled[0].is_selected():
                self._safe_click(By.ID, "id_%s_enabled" % prefix)
            return
        if enabled and not enabled[0].is_selected():
            self._safe_click(By.ID, "id_%s_enabled" % prefix)
        date_part, _, time_part = value.strip().partition(" ")
        d, m, y = date_part.split("/")
        Select(self.driver.find_element(By.ID, "id_%s_day" % prefix)).select_by_value(str(int(d)))
        Select(self.driver.find_element(By.ID, "id_%s_month" % prefix)).select_by_value(str(int(m)))
        Select(self.driver.find_element(By.ID, "id_%s_year" % prefix)).select_by_value(y)
        if time_part and self.driver.find_elements(By.ID, "id_%s_hour" % prefix):
            hh, mm = time_part.split(":")
            Select(self.driver.find_element(By.ID, "id_%s_hour" % prefix)).select_by_value(str(int(hh)))
            Select(self.driver.find_element(By.ID, "id_%s_minute" % prefix)).select_by_value(str(int(mm)))

    def _select_normalized(self, by, locator, label):
        sel = Select(self.driver.find_element(by, locator))
        target = normalize_text(label)
        for opt in sel.options:
            if normalize_text(opt.text) == target:
                sel.select_by_visible_text(opt.text)
                return
        sel.select_by_visible_text(label)

    def _apply_locator_action(self, loc, value):
        kind = loc["type"]
        if kind == "expand":
            if value.lower() == "yes":
                links = self.driver.find_elements(loc["by"], loc["value"])
                if links and links[0].get_attribute("aria-expanded") == "false":
                    self.driver.execute_script("arguments[0].click();", links[0])
                    time.sleep(0.6)
        elif kind == "text":
            self.type_text(loc["by"], loc["value"], value)
        elif kind == "optional_text":
            if not self._has_element(loc["by"], loc["value"]):
                self.skipTest("Element khong ton tai tren phien ban Moodle hien tai: %s" % loc["value"])
            self.type_text(loc["by"], loc["value"], value)
        elif kind == "password":
            self.type_password(loc["by"], loc["value"], value)
        elif kind == "select":
            self._select_normalized(loc["by"], loc["value"], value)
        elif kind == "optional_select":
            if not self._has_element(loc["by"], loc["value"]):
                self.skipTest("Element khong ton tai tren phien ban Moodle hien tai: %s" % loc["value"])
            self._select_normalized(loc["by"], loc["value"], value)
        elif kind == "checkbox":
            self.set_checkbox(loc["by"], loc["value"], value)
        elif kind == "date":
            self.set_date(loc["value"], value)
        elif kind == "editor":
            self.set_editor(loc["value"], value)
        elif kind == "choicedropdown":
            container = self.driver.find_element(loc["by"], loc["value"])
            toggle = container.find_element(By.CSS_SELECTOR, "button.dropdown-toggle")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", toggle)
            self.driver.execute_script("arguments[0].click();", toggle)
            time.sleep(0.3)
            target = normalize_text(value)
            for opt in container.find_elements(By.CSS_SELECTOR, "a[role='option']"):
                if normalize_text(opt.text) == target:
                    is_single = opt.get_attribute("data-value") == "singleactivity"
                    self.driver.execute_script("arguments[0].click();", opt)
                    if is_single:
                        WebDriverWait(self.driver, 15).until(
                            lambda d: d.execute_script("return !!document.getElementById('id_activitytype')")
                        )
                    else:
                        time.sleep(0.3)
                    return
            raise ValueError("Khong tim thay lua chon: %s" % value)
        elif kind == "autocomplete":
            WebDriverWait(self.driver, 15).until(
                lambda d: d.execute_script(
                    "var b = arguments[0];"
                    "var arr = b.querySelector('.form-autocomplete-downarrow');"
                    "var sel = b.querySelector('.form-autocomplete-selection');"
                    "return !!(arr && sel && sel.innerText.trim().length > 0);",
                    self.driver.find_element(loc["by"], loc["value"]),
                )
            )
            for _ in range(10):
                removed = self.driver.execute_script(
                    "var b = arguments[0];"
                    "var c = b.querySelector('.form-autocomplete-selection span[role=\"option\"]');"
                    "if (c) { c.click(); return true; }"
                    "return false;",
                    self.driver.find_element(loc["by"], loc["value"]),
                )
                if not removed:
                    break
                time.sleep(0.25)

            target = normalize_text(value)
            WebDriverWait(self.driver, 10).until(
                lambda d: d.execute_script(
                    "var b = arguments[0];"
                    "var sug = b.querySelector('.form-autocomplete-suggestions');"
                    "var opts = b.querySelectorAll('.form-autocomplete-suggestions li[role=\"option\"]');"
                    "if (!sug || opts.length === 0) {"
                    "  var arr = b.querySelector('.form-autocomplete-downarrow');"
                    "  if (arr) arr.click();"
                    "  return false;"
                    "}"
                    "return true;",
                    self.driver.find_element(loc["by"], loc["value"]),
                )
            )
            clicked = self.driver.execute_script(
                "var b = arguments[0], target = arguments[1];"
                "var norm = function(s){ return (s || '').replace(/\\u00a0/g, ' ').replace(/\\u200e/g, '').replace(/\\s+/g, ' ').trim(); };"
                "var opts = b.querySelectorAll('.form-autocomplete-suggestions li[role=\"option\"]');"
                "for (var i = 0; i < opts.length; i++) {"
                "  if (norm(opts[i].innerText) === target) { opts[i].click(); return true; }"
                "}"
                "return false;",
                self.driver.find_element(loc["by"], loc["value"]),
                target,
            )
            if not clicked:
                raise ValueError("Khong tim thay gia tri autocomplete: %s" % value)
            WebDriverWait(self.driver, 10).until(
                lambda d: target in normalize_text(
                    d.find_element(loc["by"], loc["value"]).find_element(
                        By.CSS_SELECTOR, ".form-autocomplete-selection"
                    ).text
                )
            )

    def _ensure_preconditions(self, locators, base_form_url):
        if TestCreateCourseLevel2._preconditions_ready:
            return
        self.open("/course/management.php")
        cat_names = self.driver.execute_script(
            "return Array.from(document.querySelectorAll('.categoryname')).map(e => e.innerText.trim());"
        )
        if "cc_cat" not in cat_names:
            self.open("/course/editcategory.php?parent=0")
            self.type_text(By.ID, "id_name", "cc_cat")
            self._safe_click(By.ID, "id_submitbutton")
            time.sleep(1)

        self.open("/course/management.php?search=cc_dup")
        dup_id = None
        for li in self.driver.find_elements(By.CSS_SELECTOR, "li.listitem-course"):
            if "cc_dup course" in li.text:
                dup_id = li.get_attribute("data-id")
                break
        if dup_id:
            TestCreateCourseLevel2._protected_ids.add(dup_id)
            self.open("/course/edit.php?id=%s" % dup_id)
            id_loc = locators["id_number"]
            if self.driver.find_element(id_loc["by"], id_loc["value"]).get_attribute("value") != "cc_dup_id":
                self.type_text(id_loc["by"], id_loc["value"], "cc_dup_id")
                btn = locators["save_display"]
                self._safe_click(btn["by"], btn["value"])
                time.sleep(1)
        else:
            self.open(base_form_url)
            self._apply_locator_action(locators["full_name"], "cc_dup course")
            self._apply_locator_action(locators["short_name"], "cc_dup")
            self._apply_locator_action(locators["id_number"], "cc_dup_id")
            btn = locators["save_display"]
            self._safe_click(btn["by"], btn["value"])
            time.sleep(1)
            m = re.search(r"id=(\d+)", self.driver.current_url)
            if m:
                TestCreateCourseLevel2._protected_ids.add(m.group(1))
        TestCreateCourseLevel2._preconditions_ready = True

    def _cleanup_course(self, course_id=None, short_name=None):
        cid = course_id
        if not cid and short_name:
            self.open("/course/management.php?search=%s" % short_name)
            for li in self.driver.find_elements(By.CSS_SELECTOR, "li.listitem-course"):
                cid = li.get_attribute("data-id")
                if cid:
                    break
        if not cid or cid in TestCreateCourseLevel2._protected_ids:
            return
        self.open("/course/delete.php?id=%s" % cid)
        for btn in self.driver.find_elements(By.CSS_SELECTOR, "button[type='submit'], input[type='submit']"):
            if "Delete" in (btn.text or btn.get_attribute("value") or ""):
                self.driver.execute_script("arguments[0].click();", btn)
                time.sleep(1.5)
                break

    def _run_level2_row(self, raw_row, locators):
        tc_id = raw_row["tc_id"]
        vals = {}
        for col, raw in raw_row.items():
            if col in CONTROL_COLUMNS:
                vals[col] = expand_value(raw)
            else:
                vals[col] = "" if raw is None or raw == "" else expand_value(raw)

        self.open(raw_row["url"])
        time.sleep(0.5)

        for col, raw in raw_row.items():
            if col in CONTROL_COLUMNS or col not in locators:
                continue
            if raw is None or raw == "":
                continue
            self._apply_locator_action(locators[col], vals[col])

        mode = (raw_row.get("verify_mode") or "").strip()
        expected = vals["expected_result"]
        created_id = None

        def extract_course_id():
            m = re.search(r"[?&](?:id|course)=(\d+)", self.driver.current_url)
            return m.group(1) if m else None

        try:
            if not mode.startswith("max_len:"):
                button = locators[raw_row["click"]]
                self._safe_click(button["by"], button["value"])
                time.sleep(0.5)

            if mode == "course_created":
                url = self.driver.current_url
                is_single_modedit = "/course/modedit.php" in url and "course=" in url
                self.assertTrue(
                    "/course/view.php?id=" in url or is_single_modedit,
                    "[%s] Khong chuyen toi trang khoa hoc (%s)" % (tc_id, url),
                )
                created_id = extract_course_id()
                if expected.startswith("!"):
                    self.assertNotIn(expected[1:], self.page_text(), "[%s] Xuat hien loi khong mong muon" % tc_id)
                elif expected and not is_single_modedit:
                    self.verify_expected(expected, tc_id)

            elif mode == "escaped_title":
                self.assertIn("/course/view.php?id=", self.driver.current_url)
                created_id = extract_course_id()
                target_loc = locators[raw_row["verify_locator"]]
                h1 = self.driver.find_element(target_loc["by"], target_loc["value"])
                self.assertEqual(normalize_text(h1.text), normalize_text(expected))
                self.assertEqual(len(h1.find_elements(By.TAG_NAME, "b")), 0)

            elif mode.startswith("max_len:"):
                limit = int(mode.split(":", 1)[1])
                target_loc = locators[raw_row["verify_locator"]]
                actual_val = self.driver.find_element(target_loc["by"], target_loc["value"]).get_attribute("value")
                self.assertEqual(len(actual_val), limit, "[%s] Khong cat dung gioi han %d" % (tc_id, limit))
                button = locators[raw_row["click"]]
                self._safe_click(button["by"], button["value"])
                time.sleep(0.5)
                self.assertIn("/course/view.php?id=", self.driver.current_url)
                created_id = extract_course_id()
                self.verify_expected(expected, tc_id)

            elif mode == "not_present":
                target_loc = locators[raw_row["verify_locator"]]
                self.assertFalse(self._has_element(target_loc["by"], target_loc["value"]))

            elif mode == "fix_and_resubmit":
                parts = [p.strip() for p in expected.split("|") if p.strip()]
                first_expected = parts[0] if len(parts) > 1 else expected
                second_expected = parts[1] if len(parts) > 1 else expected
                self.verify_expected(first_expected, tc_id)
                target_loc = locators[raw_row["verify_locator"]]
                self.type_text(target_loc["by"], target_loc["value"], vals["second_short_name"])
                button = locators[raw_row["click"]]
                self._safe_click(button["by"], button["value"])
                time.sleep(0.5)
                self.assertIn("/course/view.php?id=", self.driver.current_url)
                created_id = extract_course_id()
                self.verify_expected(second_expected, tc_id)

            elif mode in ("post_check", "hidden_in_mgmt"):
                self.assertIn("/course/view.php?id=", self.driver.current_url)
                created_id = extract_course_id()
                post_url = raw_row["post_url"].format(
                    course_id=created_id or "",
                    short_name=vals.get("short_name", ""),
                )
                self.open(post_url)
                v_loc_name = (raw_row.get("verify_locator") or "").strip()
                if v_loc_name:
                    v_loc = locators[v_loc_name]
                    if v_loc_name == "category_selection":
                        WebDriverWait(self.driver, 15).until(
                            lambda d: (
                                lambda t: len(t) > 0 and "No selection" not in t
                            )(normalize_text(d.find_element(v_loc["by"], v_loc["value"]).text))
                        )
                    text = self.driver.find_element(v_loc["by"], v_loc["value"]).text
                    for part in expected.split("|"):
                        if part.strip():
                            self.assertIn(part.strip(), text, "[%s] Khong thay %s" % (tc_id, part))
                    if mode == "hidden_in_mgmt":
                        li = self.driver.find_element(v_loc["by"], v_loc["value"])
                        hidden_ctrl = li.find_elements(By.CSS_SELECTOR, "a[data-action='show'], a[title='Show']")
                        self.assertTrue(bool(hidden_ctrl) or "dimmed" in (li.get_attribute("class") or ""))
                else:
                    self.verify_expected(expected, tc_id)

            elif mode == "save_return_mgmt":
                self.assertIn("/course/management.php", self.driver.current_url)
                self.verify_expected(expected, tc_id)
                self._cleanup_course(short_name=vals.get("short_name", ""))
                return

            else:
                self.verify_expected(expected, tc_id)
        finally:
            if created_id:
                self._cleanup_course(course_id=created_id)

    def test_create_course_level2(self):
        locators = read_locators(LOCATOR_FILE)
        rows = read_data(DATA_FILE)
        if rows:
            self._ensure_preconditions(locators, rows[0]["url"])

        print("\n" + "=" * 76)
        print("Level 2 - Data-Driven with Locators (Feature 001: Create Course)")
        print("=" * 76)

        passed = 0
        skipped = 0
        failed = 0
        start_all = time.perf_counter()

        for row in rows:
            with self.subTest(tc_id=row["tc_id"]):
                tc_start = time.perf_counter()
                status_label = "FAIL"
                print("Running %-10s - %-50s" % (row["tc_id"], row["tc_name"][:50]), end=" ", flush=True)
                try:
                    self._run_level2_row(row, locators)
                    status_label = "PASS"
                    passed += 1
                except unittest.SkipTest:
                    status_label = "SKIP"
                    skipped += 1
                    raise
                except Exception:
                    failed += 1
                    raise
                finally:
                    print("[%s | %5.2fs]" % (status_label, time.perf_counter() - tc_start), flush=True)

        total_time = time.perf_counter() - start_all
        print("=" * 76)
        print("Level 2 Summary: %d passed, %d skipped, %d failed (Total: %d in %.2fs)" %
              (passed, skipped, failed, passed + skipped + failed, total_time))
        print("=" * 76)


if __name__ == "__main__":
    unittest.main(verbosity=2)
