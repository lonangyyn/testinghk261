"""F001 - Create Course  |  Tester: Doan Thi Huong Lan
Level 1: data-driven - data/F001_create_course.csv (50 test cases tu Project #2)
Chay:  python level1/test_F001_create_course.py
"""
import os
import random
import re
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium import webdriver  # noqa: E402
from selenium.common.exceptions import (  # noqa: E402
    ElementClickInterceptedException,
    NoSuchElementException,
    StaleElementReferenceException,
    WebDriverException,
)
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import Select, WebDriverWait  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402
from common.data_reader import data_path, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F001_create_course.csv")
CHROME_BINARY = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BRAVE_BINARY = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
COURSE_EDIT_URL = "/course/edit.php?category=1&returnto=catmanage"

BUTTONS = {
    "save_display": "id_saveanddisplay",
    "save_return": "id_saveandreturn",
    "cancel": "id_cancel",
}


def build_driver_with_brave_fallback(browser=None):
    """Dung driver mac dinh theo config.py; neu may khong cai Chrome ma co Brave thi dung Brave."""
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
    """Mo rong gia tri trong CSV: {EMPTY}, {CHAR1}, {RAND}, {a*254} (ke ca ghep {b*250}{RAND})."""
    if raw is None or raw == "" or raw == "{EMPTY}":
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


class TestCreateCourse(MoodleBaseTest):
    # dung tai khoan admin (mac dinh cua MoodleBaseTest)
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

    def _expand_all(self):
        links = self.driver.find_elements(By.CSS_SELECTOR, "a.collapseexpand")
        if links and links[0].get_attribute("aria-expanded") == "false":
            self.driver.execute_script("arguments[0].click();", links[0])
            time.sleep(0.6)

    def _select_normalized(self, by, locator, label):
        if not label:
            return
        sel = Select(self.driver.find_element(by, locator))
        target = normalize_text(label)
        for opt in sel.options:
            if normalize_text(opt.text) == target:
                sel.select_by_visible_text(opt.text)
                return
        sel.select_by_visible_text(label)

    def _select_format(self, label):
        if not label:
            return
        container = self.driver.find_elements(By.ID, "fitem_id_format")
        if container and container[0].find_elements(By.CSS_SELECTOR, "button.dropdown-toggle"):
            toggle = container[0].find_element(By.CSS_SELECTOR, "button.dropdown-toggle")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", toggle)
            self.driver.execute_script("arguments[0].click();", toggle)
            time.sleep(0.3)
            target = normalize_text(label)
            for opt in container[0].find_elements(By.CSS_SELECTOR, "a[role='option']"):
                if normalize_text(opt.text) == target:
                    is_single = opt.get_attribute("data-value") == "singleactivity"
                    self.driver.execute_script("arguments[0].click();", opt)
                    if is_single:
                        WebDriverWait(self.driver, 15).until(
                            lambda d: d.execute_script("return !!document.getElementById('id_activitytype')")
                        )
                        self._select_normalized(By.ID, "id_activitytype", "Forum")
                    else:
                        time.sleep(0.3)
                    return
            raise ValueError("Khong tim thay course format: %s" % label)
        self._select_normalized(By.ID, "id_format", label)

    def _set_category(self, category_name):
        if not category_name:
            return
        WebDriverWait(self.driver, 15).until(
            lambda d: d.execute_script(
                "var b = document.getElementById('fitem_id_category');"
                "if (!b) return false;"
                "var arr = b.querySelector('.form-autocomplete-downarrow');"
                "var sel = b.querySelector('.form-autocomplete-selection');"
                "return !!(arr && sel && sel.innerText.trim().length > 0);"
            )
        )
        # Xoa cac category dang duoc chon san (vd Category 1) bang JS tranh stale element khi Moodle re-render
        for _ in range(10):
            removed = self.driver.execute_script(
                "var c = document.querySelector('#fitem_id_category .form-autocomplete-selection span[role=\"option\"]');"
                "if (c) { c.click(); return true; }"
                "return false;"
            )
            if not removed:
                break
            time.sleep(0.25)

        target = normalize_text(category_name)
        WebDriverWait(self.driver, 10).until(
            lambda d: d.execute_script(
                "var b = document.getElementById('fitem_id_category');"
                "var sug = b.querySelector('.form-autocomplete-suggestions');"
                "var opts = b.querySelectorAll('.form-autocomplete-suggestions li[role=\"option\"]');"
                "if (!sug || opts.length === 0) {"
                "  var arr = b.querySelector('.form-autocomplete-downarrow');"
                "  if (arr) arr.click();"
                "  return false;"
                "}"
                "return true;"
            )
        )
        clicked = self.driver.execute_script(
            "var target = arguments[0];"
            "var norm = function(s){ return (s || '').replace(/\\u00a0/g, ' ').replace(/\\u200e/g, '').replace(/\\s+/g, ' ').trim(); };"
            "var opts = document.querySelectorAll('#fitem_id_category .form-autocomplete-suggestions li[role=\"option\"]');"
            "for (var i = 0; i < opts.length; i++) {"
            "  if (norm(opts[i].innerText) === target) { opts[i].click(); return true; }"
            "}"
            "return false;",
            target,
        )
        if not clicked:
            raise ValueError("Khong tim thay category trong autocomplete: %s" % category_name)
        WebDriverWait(self.driver, 10).until(
            lambda d: target in normalize_text(
                d.find_element(By.CSS_SELECTOR, "#fitem_id_category .form-autocomplete-selection").text
            )
        )

    def _ensure_preconditions(self):
        if TestCreateCourse._preconditions_ready:
            return
        # 1. Bao dam category cc_cat ton tai cho TC-001-013
        self.open("/course/management.php")
        cat_names = self.driver.execute_script(
            "return Array.from(document.querySelectorAll('.categoryname')).map(e => e.innerText.trim());"
        )
        if "cc_cat" not in cat_names:
            self.open("/course/editcategory.php?parent=0")
            self.type_text(By.ID, "id_name", "cc_cat")
            self._safe_click(By.ID, "id_submitbutton")
            time.sleep(1)

        # 2. Bao dam khoa hoc nen cc_dup / cc_dup_id ton tai cho TC-001-005, 007, 036
        self.open("/course/management.php?search=cc_dup")
        items = self.driver.find_elements(By.CSS_SELECTOR, "li.listitem-course")
        dup_id = None
        for li in items:
            if "cc_dup course" in li.text:
                dup_id = li.get_attribute("data-id")
                break
        if dup_id:
            TestCreateCourse._protected_ids.add(dup_id)
            self.open("/course/edit.php?id=%s" % dup_id)
            cur_idnum = self.driver.find_element(By.ID, "id_idnumber").get_attribute("value")
            if cur_idnum != "cc_dup_id":
                self.type_text(By.ID, "id_idnumber", "cc_dup_id")
                self._safe_click(By.ID, "id_saveanddisplay")
                time.sleep(1)
        else:
            self.open(COURSE_EDIT_URL)
            self.type_text(By.ID, "id_fullname", "cc_dup course")
            self.type_text(By.ID, "id_shortname", "cc_dup")
            self.type_text(By.ID, "id_idnumber", "cc_dup_id")
            self._safe_click(By.ID, "id_saveanddisplay")
            time.sleep(1)
            m = re.search(r"id=(\d+)", self.driver.current_url)
            if m:
                TestCreateCourse._protected_ids.add(m.group(1))

        TestCreateCourse._preconditions_ready = True

    def _cleanup_course(self, course_id=None, short_name=None):
        """Don dep khoa hoc tam vua tao de giu Moodle sach & chay lai nhieu lan khong trung."""
        cid = course_id
        if not cid and short_name:
            self.open("/course/management.php?search=%s" % short_name)
            for li in self.driver.find_elements(By.CSS_SELECTOR, "li.listitem-course"):
                cid = li.get_attribute("data-id")
                if cid:
                    break
        if not cid or cid in TestCreateCourse._protected_ids:
            return
        self.open("/course/delete.php?id=%s" % cid)
        for btn in self.driver.find_elements(By.CSS_SELECTOR, "button[type='submit'], input[type='submit']"):
            if "Delete" in (btn.text or btn.get_attribute("value") or ""):
                self.driver.execute_script("arguments[0].click();", btn)
                time.sleep(1.5)
                break

    def _verify_and_cleanup(self, row, vals):
        tc_id = row["tc_id"]
        mode = (row.get("verify_mode") or "").strip()
        expected = vals["expected_result"]
        created_id = None

        def extract_course_id():
            m = re.search(r"[?&](?:id|course)=(\d+)", self.driver.current_url)
            return m.group(1) if m else None

        try:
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
                self.assertIn("/course/view.php?id=", self.driver.current_url, "[%s] Khong tao duoc khoa hoc" % tc_id)
                created_id = extract_course_id()
                h1 = self.driver.find_element(By.CSS_SELECTOR, "#page-header h1, h1.h2, h1")
                self.assertEqual(normalize_text(h1.text), normalize_text(expected), "[%s] Tieu de khong khop ky tu dac biet" % tc_id)
                self.assertEqual(len(h1.find_elements(By.TAG_NAME, "b")), 0, "[%s] The <b> bi render HTML!" % tc_id)

            elif mode == "hidden_in_mgmt":
                self.assertIn("/course/view.php?id=", self.driver.current_url)
                created_id = extract_course_id()
                self.open("/course/management.php?search=%s" % vals["short_name"])
                self.verify_expected(expected, tc_id)
                li = self.driver.find_element(By.CSS_SELECTOR, "li.listitem-course[data-id='%s']" % created_id)
                hidden_ctrl = li.find_elements(By.CSS_SELECTOR, "a[data-action='show'], a[title='Show']")
                self.assertTrue(
                    bool(hidden_ctrl) or "dimmed" in (li.get_attribute("class") or ""),
                    "[%s] Khoa hoc khong o trang thai an (Hide)" % tc_id,
                )

            elif mode.startswith("in_category:"):
                cat_name = mode.split(":", 1)[1]
                self.assertIn("/course/view.php?id=", self.driver.current_url)
                created_id = extract_course_id()
                self.verify_expected(expected, tc_id)
                # Moodle 5.x khong hien ten category tren course/view.php -> kiem tra lai trong course edit settings
                self.open("/course/edit.php?id=%s" % created_id)
                WebDriverWait(self.driver, 15).until(
                    lambda d: d.execute_script(
                        "var s = document.querySelector('#fitem_id_category .form-autocomplete-selection');"
                        "if (!s) return false;"
                        "var t = s.innerText.trim();"
                        "return t.length > 0 && t.indexOf('No selection') === -1;"
                    )
                )
                sel_text = self.driver.find_element(
                    By.CSS_SELECTOR, "#fitem_id_category .form-autocomplete-selection"
                ).text
                self.assertIn(cat_name, sel_text, "[%s] Khoa hoc khong thuoc category %s" % (tc_id, cat_name))

            elif mode.startswith("max_len_short:") or mode.startswith("max_len_id:"):
                limit = int(mode.split(":", 1)[1])
                field_id = "id_shortname" if mode.startswith("max_len_short:") else "id_idnumber"
                actual_val = self.driver.find_element(By.ID, field_id).get_attribute("value")
                self.assertEqual(len(actual_val), limit, "[%s] O %s khong cat dung gioi han %d" % (tc_id, field_id, limit))
                self._safe_click(By.ID, BUTTONS[row["button"]])
                time.sleep(0.5)
                self.assertIn("/course/view.php?id=", self.driver.current_url, "[%s] Luu sau khi cat do dai that bai" % tc_id)
                created_id = extract_course_id()
                self.verify_expected(expected, tc_id)

            elif mode == "cancelled":
                self.assertNotIn("/course/view.php?id=", self.driver.current_url, "[%s] Cancel nhung van tao course" % tc_id)
                self.assertFalse(self._has_element(By.ID, "id_fullname"), "[%s] Van con tren form edit" % tc_id)

            elif mode == "fix_and_resubmit":
                self.verify_expected("Missing short name", tc_id)
                self.type_text(By.ID, "id_shortname", vals["second_short_name"])
                self._safe_click(By.ID, BUTTONS[row["button"]])
                time.sleep(0.5)
                self.assertIn("/course/view.php?id=", self.driver.current_url, "[%s] Sua loi xong nhung khong tao duoc" % tc_id)
                created_id = extract_course_id()
                self.verify_expected(expected, tc_id)

            elif mode == "verify_mgmt":
                self.assertIn("/course/view.php?id=", self.driver.current_url)
                created_id = extract_course_id()
                self.open("/course/management.php?search=%s" % vals["short_name"])
                self.verify_expected(expected, tc_id)

            elif mode == "save_return_mgmt":
                self.assertIn("/course/management.php", self.driver.current_url, "[%s] Khong quay ve management.php" % tc_id)
                self.verify_expected(expected, tc_id)
                self._cleanup_course(short_name=vals["short_name"])
                return

            else:
                self.verify_expected(expected, tc_id)
        finally:
            if created_id:
                self._cleanup_course(course_id=created_id)

    def test_create_course(self):
        self._ensure_preconditions()
        print("\n" + "=" * 76)
        print("Level 1 - Data-Driven Testing (Feature 001: Create Course)")
        print("=" * 76)

        passed = 0
        skipped = 0
        failed = 0
        start_all = time.perf_counter()

        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                tc_start = time.perf_counter()
                status_label = "FAIL"
                print("Running %-10s - %-50s" % (row["tc_id"], row["tc_name"][:50]), end=" ", flush=True)
                try:
                    vals = {k: expand_value(v) for k, v in row.items()}
                    mode = (row.get("verify_mode") or "").strip()

                    self.open(COURSE_EDIT_URL)
                    time.sleep(0.5)

                    if vals.get("expand_all").lower() == "yes":
                        self._expand_all()

                    # Kiem tra cac truong da bi go bo tren Moodle 5.x (vd id_numsections, id_role_3)
                    if vals.get("num_sections") and not self._has_element(By.ID, "id_numsections"):
                        self.skipTest("Moodle 5.x khong con id_numsections tren form Add a new course")
                    if vals.get("role_teacher") and not self._has_element(By.ID, "id_role_3"):
                        self.skipTest("Moodle 5.x khong con id_role_3 tren form Add a new course")

                    self.type_text(By.ID, "id_fullname", vals["full_name"])
                    self.type_text(By.ID, "id_shortname", vals["short_name"])
                    if vals.get("id_number"):
                        self.type_text(By.ID, "id_idnumber", vals["id_number"])
                    if vals.get("category"):
                        self._set_category(vals["category"])
                    if vals.get("visibility"):
                        self._select_normalized(By.ID, "id_visible", vals["visibility"])

                    self.set_date("startdate", vals.get("start_date", ""))
                    self.set_date("enddate", vals.get("end_date", ""))

                    if vals.get("format"):
                        self._select_format(vals["format"])
                    if vals.get("num_sections"):
                        self._select_normalized(By.ID, "id_numsections", vals["num_sections"])
                    if vals.get("course_layout"):
                        self._select_normalized(By.ID, "id_coursedisplay", vals["course_layout"])
                    if vals.get("force_lang"):
                        self._select_normalized(By.ID, "id_lang", vals["force_lang"])
                    if vals.get("news_items"):
                        self._select_normalized(By.ID, "id_newsitems", vals["news_items"])
                    if vals.get("show_grades"):
                        self._select_normalized(By.ID, "id_showgrades", vals["show_grades"])
                    if vals.get("max_bytes"):
                        self._select_normalized(By.ID, "id_maxbytes", vals["max_bytes"])
                    if vals.get("enable_completion"):
                        self._select_normalized(By.ID, "id_enablecompletion", vals["enable_completion"])
                    if vals.get("group_mode"):
                        self._select_normalized(By.ID, "id_groupmode", vals["group_mode"])
                    if vals.get("role_teacher"):
                        self.type_text(By.ID, "id_role_3", vals["role_teacher"])

                    # Voi max_len_* thi kiem tra truc tiep gia tri input truoc khi submit
                    if not (mode.startswith("max_len_short:") or mode.startswith("max_len_id:")):
                        self._safe_click(By.ID, BUTTONS[row["button"]])
                        time.sleep(0.5)

                    self._verify_and_cleanup(row, vals)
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
        print("Level 1 Summary: %d passed, %d skipped, %d failed (Total: %d in %.2fs)" %
              (passed, skipped, failed, passed + skipped + failed, total_time))
        print("=" * 76)


if __name__ == "__main__":
    unittest.main(verbosity=2)
