"""NF - F001 Create Course  |  Tester: Doan Thi Huong Lan

Gom 3 Non-functional Requirements (vuot muc toi thieu >= 2 NFR/sinh vien theo de):
1. NFR-01 PERFORMANCE (Page Load & Save Response Time):
   - Testing Type    : Performance Testing (Response Time)
   - Testing Approach: Automation script mo form va tao moi course lap lai 5 lan, tinh trung binh thoi gian phan hoi.
   - Testing Tool    : Python + Selenium WebDriver + Browser Navigation Timing API + time.perf_counter()
   - Criteria        : Thoi gian tai form <= 3.0 giay; thoi gian luu course <= 3.0 giay.

2. NFR-02 SECURITY (Authorization / Access Control):
   - Testing Type    : Security Testing (Role-Based Access Control)
   - Testing Approach: Negative security testing - dung tai khoan khong co quyen Admin (chua dang nhap, Student, Teacher)
                       truy cap truc tiep URL tao khoa hoc (/course/edit.php?category=1) va kiem tra he thong chan quyen.
   - Testing Tool    : Python + Selenium WebDriver
   - Criteria        : 100% truong hop khong co quyen bi chan/chuyen huong, khong hien form tao course.

3. NFR-03 USABILITY (Responsive Layout):
   - Testing Type    : Usability / Compatibility Testing (Responsive UI)
   - Testing Approach: Thay doi kich thuoc viewport cho Mobile (375x812), Tablet (768x1024), Laptop (1366x900),
                       kiem tra khong bi tran ngang (scrollWidth <= clientWidth) va cac control chinh hien thi/bam duoc.
   - Testing Tool    : Python + Selenium WebDriver (set_window_size + JavaScript DOM metrics)
   - Criteria        : Khong xuat hien thanh cuon ngang, cac o nhap va nut luu/huy hien thi day du o moi kich thuoc.
"""
import os
import re
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium import webdriver  # noqa: E402
from selenium.common.exceptions import ElementClickInterceptedException, WebDriverException  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402

CHROME_BINARY = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BRAVE_BINARY = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
MAX_SECONDS = 3.0
RUNS = 5
SCREENS = [(375, 812), (768, 1024), (1366, 900)]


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


class NFCreateCourse(MoodleBaseTest):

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

    def _safe_click(self, by, locator):
        el = self.driver.find_element(by, locator)
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        try:
            el.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", el)

    def _cleanup_course(self, course_id):
        if not course_id or course_id in ("1", "2", "3"):
            return
        self.open("/course/delete.php?id=%s" % course_id)
        for btn in self.driver.find_elements(By.CSS_SELECTOR, "button[type='submit'], input[type='submit']"):
            if "Delete" in (btn.text or btn.get_attribute("value") or ""):
                self.driver.execute_script("arguments[0].click();", btn)
                time.sleep(1.0)
                break

    # ---------- NFR 1: PERFORMANCE ----------
    def test_01_open_form_response_time(self):
        times = []
        for i in range(RUNS):
            t = self.measure_page_load("/course/edit.php?category=1")
            print("[NFR-Perf-Open] Lan %d: %.3fs" % (i + 1, t))
            times.append(t)
        avg = sum(times) / len(times)
        print("[NFR-Perf-Open] Trung binh: %.3fs (Nguong <= %.1fs)" % (avg, MAX_SECONDS))
        self.assertLessEqual(avg, MAX_SECONDS)

    def test_02_save_course_response_time(self):
        times = []
        created_ids = []
        try:
            for i in range(RUNS):
                ts = int(time.time() * 1000)
                fullname = "NF_Course_%d_%d" % (ts, i)
                shortname = "nf_c_%d_%d" % (ts, i)
                self.open("/course/edit.php?category=1")
                self.type_text(By.ID, "id_fullname", fullname)
                self.type_text(By.ID, "id_shortname", shortname)

                start = time.perf_counter()
                self._safe_click(By.ID, "id_saveanddisplay")
                WebDriverWait(self.driver, 25).until(
                    lambda d: "/course/view.php?id=" in d.current_url
                    and fullname in d.find_element(By.TAG_NAME, "body").text
                )
                elapsed = time.perf_counter() - start
                times.append(elapsed)
                print("[NFR-Perf-Save] Lan %d: %.3fs" % (i + 1, elapsed))

                m = re.search(r"id=(\d+)", self.driver.current_url)
                if m:
                    created_ids.append(m.group(1))
        finally:
            for cid in created_ids:
                self._cleanup_course(cid)

        avg = sum(times) / len(times)
        print("[NFR-Perf-Save] Trung binh: %.3fs (Nguong <= %.1fs)" % (avg, MAX_SECONDS))
        self.assertLessEqual(avg, MAX_SECONDS)

    # ---------- NFR 2: SECURITY (AUTHORIZATION) ----------
    def test_03_unauthorized_access_blocked(self):
        student_user = getattr(config, "STUDENT_USER", "shared_student")
        student_pass = getattr(config, "STUDENT_PASS", "123456")

        # 1. Chua dang nhap
        anon_driver = build_driver_with_brave_fallback()
        try:
            anon_driver.get(config.BASE_URL + "/course/edit.php?category=1")
            WebDriverWait(anon_driver, 15).until(lambda d: "/login/index.php" in d.current_url)
            self.assertIn("/login/index.php", anon_driver.current_url)
            self.assertEqual(len(anon_driver.find_elements(By.ID, "id_fullname")), 0)
            print("[NFR-Security] Anonymous user -> redirected to:", anon_driver.current_url)
        finally:
            anon_driver.quit()

        # 2. Tai khoan Student va Teacher khong co quyen tao course
        for role, user, pw in [
            ("Student", student_user, student_pass),
            ("Teacher", config.TEACHER_USER, config.TEACHER_PASS),
        ]:
            with self.subTest(role=role, user=user):
                drv = build_driver_with_brave_fallback()
                try:
                    drv.get(config.BASE_URL + "/login/index.php")
                    drv.find_element(By.ID, "username").clear()
                    drv.find_element(By.ID, "username").send_keys(user)
                    drv.find_element(By.ID, "password").clear()
                    drv.find_element(By.ID, "password").send_keys(pw)
                    drv.find_element(By.ID, "loginbtn").click()
                    WebDriverWait(drv, 25).until(lambda d: "/login/index.php" not in d.current_url)

                    drv.get(config.BASE_URL + "/course/edit.php?category=1")
                    body = drv.find_element(By.TAG_NAME, "body").text
                    self.assertEqual(len(drv.find_elements(By.ID, "id_fullname")), 0)
                    self.assertTrue(
                        "permissions" in body.lower() or "nopermissions" in body.lower(),
                        "[%s] Khong thay thong bao chan quyen: %s" % (role, body[:200]),
                    )
                    print("[NFR-Security] %s (%s) -> blocked with permission error" % (role, user))
                    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots")
                    os.makedirs(folder, exist_ok=True)
                    drv.save_screenshot(os.path.join(folder, "nf_f001_security_%s.png" % role.lower()))
                finally:
                    drv.quit()

    # ---------- NFR 3: USABILITY / RESPONSIVE ----------
    def test_04_create_course_responsive_layout(self):
        for w, h in SCREENS:
            with self.subTest(size="%dx%d" % (w, h)):
                self.driver.set_window_size(w, h)
                self.open("/course/edit.php?category=1&returnto=catmanage")
                time.sleep(0.5)

                scroll_w = self.driver.execute_script("return document.documentElement.scrollWidth")
                client_w = self.driver.execute_script("return document.documentElement.clientWidth")
                print("[NFR-Usability] %dx%d -> scrollWidth=%d, clientWidth=%d" % (w, h, scroll_w, client_w))
                self.assertLessEqual(
                    scroll_w, client_w,
                    "Bi tran cuon ngang o man hinh %dx%d (%d > %d)" % (w, h, scroll_w, client_w),
                )

                for fid in ("id_fullname", "id_shortname", "id_saveanddisplay", "id_cancel"):
                    el = self.driver.find_element(By.ID, fid)
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
                    self.assertTrue(el.is_displayed(), "%s bi an o %dx%d" % (fid, w, h))
                    self.assertTrue(el.is_enabled(), "%s bi vo hieu o %dx%d" % (fid, w, h))

                self.screenshot("nf_f001_responsive_%dx%d" % (w, h))


if __name__ == "__main__":
    unittest.main(verbosity=2)
