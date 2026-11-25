"""Lop test cha: mo trinh duyet, login Moodle, va vai ham tien ich dung chung.
Moi file test chi can ke thua MoodleBaseTest.
"""
import os
import sys
import time
import unittest

from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException, UnexpectedAlertPresentException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402


def create_driver(browser=None):
    browser = (browser or config.BROWSER).lower()
    if browser == "firefox":
        options = webdriver.FirefoxOptions()
        if config.HEADLESS:
            options.add_argument("-headless")
        driver = webdriver.Firefox(options=options)
    elif browser == "edge":
        options = webdriver.EdgeOptions()
        if config.HEADLESS:
            options.add_argument("--headless=new")
        driver = webdriver.Edge(options=options)
    else:
        options = webdriver.ChromeOptions()
        options.add_argument("--lang=en")
        if config.HEADLESS:
            options.add_argument("--headless=new")
        driver = webdriver.Chrome(options=options)  # Selenium 4 tu tai driver
    driver.set_window_size(1366, 900)
    driver.implicitly_wait(config.IMPLICIT_WAIT)
    return driver


class MoodleBaseTest(unittest.TestCase):
    # lop con doi lai neu can dung teacher
    USERNAME = config.ADMIN_USER
    PASSWORD = config.ADMIN_PASS

    def setUp(self):
        self.driver = create_driver()
        self.login(self.USERNAME, self.PASSWORD)

    def tearDown(self):
        self.driver.quit()

    # ---------- dieu huong ----------
    def open(self, path):
        url = path if path.startswith("http") else config.BASE_URL + path
        try:
            self.driver.get(url)
        except UnexpectedAlertPresentException:
            # Moodle hoi "Leave page?" khi form dang nhap do -> dong y roi mo lai
            self.driver.switch_to.alert.accept()
            self.driver.get(url)

    def login(self, username, password):
        self.open("/login/index.php")
        self.driver.find_element(By.ID, "username").clear()
        self.driver.find_element(By.ID, "username").send_keys(username)
        self.driver.find_element(By.ID, "password").send_keys(password)
        self.driver.find_element(By.ID, "loginbtn").click()

    def open_add_activity_form(self, module, course_id, section=0):
        """module: assign / quiz / forum ... (vao thang form, khoi bam qua activity chooser)"""
        self.open("/course/modedit.php?add=%s&type=&course=%s&section=%s&return=0&sr=0"
                  % (module, course_id, section))

    # ---------- thao tac form ----------
    def type_text(self, by, locator, text):
        el = self.driver.find_element(by, locator)
        el.clear()
        if text:
            el.send_keys(text)

    def type_password(self, by, locator, text):
        """O mat khau cua Moodle (passwordunmask) co khi phai bam "Click to enter text" truoc"""
        for link in self.driver.find_elements(By.CSS_SELECTOR, '[data-passwordunmask="edit"]'):
            if link.is_displayed():
                link.click()
        self.type_text(by, locator, text)

    def set_editor(self, textarea_id, text):
        """Dien o soan thao (TinyMCE/Atto) - vd Description: textarea_id = "id_introeditor" """
        self.driver.execute_script(
            "var id = arguments[0], txt = arguments[1];"
            "if (window.tinymce && tinymce.get(id)) { tinymce.get(id).setContent(txt); }"
            "var ta = document.getElementById(id); if (ta) { ta.value = txt; }"
            "var atto = document.getElementById(id + 'editable'); if (atto) { atto.innerHTML = txt; }",
            textarea_id, text)

    def measure_page_load(self, path):
        """Dung cho non-functional (performance): tra ve thoi gian tai trang (giay)"""
        self.open(path)
        ms = self.driver.execute_script(
            "var t = performance.getEntriesByType('navigation')[0];"
            "return t ? t.loadEventEnd - t.startTime : 0;")
        return ms / 1000.0

    def click(self, by, locator):
        self.driver.find_element(by, locator).click()

    def select_by_text(self, by, locator, text):
        if text:
            Select(self.driver.find_element(by, locator)).select_by_visible_text(text)

    def set_checkbox(self, by, locator, value):
        """value: "yes"/"no"/"" (rong = giu nguyen)"""
        if not value:
            return
        el = self.driver.find_element(by, locator)
        want = value.strip().lower() in ("yes", "y", "1", "true", "x")
        if el.is_selected() != want:
            el.click()

    def set_date(self, prefix, value):
        """Dien date_time_selector cua Moodle.
        prefix: vd "duedate" -> id_duedate_day, id_duedate_month ...
        value : "dd/mm/yyyy HH:MM" | "off" = tat ngay (bo tick Enable) | "" = giu mac dinh
        """
        value = (value or "").strip()
        if not value:
            return
        enabled = self.driver.find_elements(By.ID, "id_%s_enabled" % prefix)
        if value.lower() == "off":
            if enabled and enabled[0].is_selected():
                enabled[0].click()
            return
        if enabled and not enabled[0].is_selected():
            enabled[0].click()
        date_part, _, time_part = value.strip().partition(" ")
        d, m, y = date_part.split("/")
        Select(self.driver.find_element(By.ID, "id_%s_day" % prefix)).select_by_value(str(int(d)))
        Select(self.driver.find_element(By.ID, "id_%s_month" % prefix)).select_by_value(str(int(m)))
        Select(self.driver.find_element(By.ID, "id_%s_year" % prefix)).select_by_value(y)
        if time_part and self.driver.find_elements(By.ID, "id_%s_hour" % prefix):
            hh, mm = time_part.split(":")
            Select(self.driver.find_element(By.ID, "id_%s_hour" % prefix)).select_by_value(str(int(hh)))
            Select(self.driver.find_element(By.ID, "id_%s_minute" % prefix)).select_by_value(str(int(mm)))

    # ---------- kiem tra ----------
    def page_text(self):
        return self.driver.find_element(By.TAG_NAME, "body").text

    def field_error(self, field_id):
        """Lay text loi hien duoi 1 o input, vd field_error("name") -> id_error_name"""
        try:
            return self.driver.find_element(By.ID, "id_error_" + field_id).text
        except NoSuchElementException:
            return ""

    def verify_expected(self, expected, tc_id=""):
        """So sanh cot "expected_result" trong file data voi text tren trang.
        Co the ghi nhieu doan text cach nhau boi dau | -> tat ca phai xuat hien.
        """
        text = self.page_text()
        for part in expected.split("|"):
            part = part.strip()
            if part:
                self.assertIn(part, text, "[%s] Khong thay text mong doi: %s" % (tc_id, part))

    def screenshot(self, name):
        folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots")
        os.makedirs(folder, exist_ok=True)
        self.driver.save_screenshot(os.path.join(folder, "%s_%d.png" % (name, int(time.time()))))
