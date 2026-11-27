"""NF - F002 Add New User  |  Tester: Bui Thi Ngoc Huyen
Loai NFR: SECURITY (kiem thu bao mat chuc nang Add a new user)
Cong cu : Python 3 + Selenium WebDriver 4 + unittest (data-driven: data/NF_F002_security.csv)

Yeu cau phi chuc nang (moi yeu cau = 1 test method, cac ca con lay tu file CSV theo cot "nfr"):
  NF-002-01 password : mat khau duoc bao ve - o nhap bi che, gui bang POST, khong bi tra ve trong HTML
  NF-002-02 xss      : du lieu nhap vao form duoc luu/hien thi an toan - khong thuc thi script (Stored XSS)
  NF-002-03 access   : chi admin moi vao duoc trang Add a new user / Browse list of users bang URL truc tiep
  NF-002-04 csrf     : form chi duoc chap nhan khi co sesskey hop le cua phien hien tai (chong CSRF)
  NF-002-05 sqli     : nhap chuoi SQL injection khong gay loi CSDL, du lieu duoc tu choi hoac luu nguyen van

Cot trong file data:
  tc_id, nfr, tc_name
  actor           : admin | noperm (user thuong, khong co quyen tao user) | anonymous | logged_out
  action          : cach thuc hien (xem ham run_<action> ben duoi)
  field           : id cua o nhap tren form (vd id_firstname)
  payload         : du lieu tan cong / mat khau / URL (voi action open_url)
  expect_created  : yes = user phai duoc tao | no = user KHONG duoc tao | trong = khong kiem tra
  expected_result : text phai xuat hien tren trang (nhieu doan cach nhau boi |)

Chay:  python nonfunctional/NF_F002_security_add_user.py
       set TC_FILTER=NF-002-02,NF-002-04a  -> chi chay cac ca co tien to nay
User tao ra trong qua trinh test duoc xoa ngay sau moi ca.
"""
import hashlib
import os
import re
import sys
import tempfile
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.common.exceptions import NoAlertPresentException, UnexpectedAlertPresentException  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "NF_F002_security.csv")
if os.environ.get("HEADLESS"):
    config.HEADLESS = True

LOGIN_URL = "/login/index.php"
FORM_URL = "/user/editadvanced.php?id=-1"
USER_LIST_URL = "/admin/user.php"
PROFILE_URL = "/user/profile.php?id=%s"
EDIT_URL = "/user/editadvanced.php?id=%s"

XSS_MARKER = "NFXSS"           # moi payload XSS deu goi alert('NFXSS..') de nhan biet
DB_ERRORS = ["error reading from database", "error writing to database",
             "dmlreadexception", "dmlwriteexception", "sql syntax"]
DEFAULT_PASSWORD = "Test@12345"

NOPERM_USER = {"username": "f002_noperm", "password": DEFAULT_PASSWORD, "email": "f002_noperm@example.com"}
DUP_USER = {"username": "dupuser041", "email": "dup-email@example.com"}


class NFAddUserSecurity(MoodleBaseTest):
    # setUp cua MoodleBaseTest: mo trinh duyet + dang nhap admin

    @classmethod
    def setUpClass(cls):
        cls.rows = read_data(DATA_FILE)
        only = [x.strip() for x in os.environ.get("TC_FILTER", "").split(",") if x.strip()]
        if only:
            cls.rows = [r for r in cls.rows if any(r["tc_id"].startswith(x) for x in only)]

    def setUp(self):
        super().setUp()
        self.actor = "admin"
        self.alerts = []        # text cua moi hop thoai alert bat duoc trong 1 ca

    # ================== 5 yeu cau phi chuc nang ==================
    def test_NF_002_01_password_protection(self):
        self.run_rows("password")

    def test_NF_002_02_stored_xss(self):
        self.run_rows("xss")

    def test_NF_002_03_access_control(self):
        self.prepare_users()
        self.run_rows("access")

    def test_NF_002_04_csrf_sesskey(self):
        self.run_rows("csrf")

    def test_NF_002_05_sql_injection(self):
        self.run_rows("sqli")

    def run_rows(self, nfr):
        rows = [r for r in self.rows if r["nfr"].strip() == nfr]
        if not rows:
            self.skipTest("khong co dong nao cho nfr=%s (TC_FILTER?)" % nfr)
        if nfr == "password":
            self.prepare_users()
        for row in rows:
            with self.subTest(tc_id=row["tc_id"]):
                print("\nRunning", row["tc_id"], "-", row["tc_name"])
                self.alerts = []
                getattr(self, "run_" + row["action"].strip())(row)
                print("   -> PASS")

    # ================== NF-002-01: mat khau ==================
    def run_mask(self, row):
        """O mat khau: type=password (trinh duyet hien thi dau cham), khong goi y luu/tu dien,
        va sau khi roi o, mat khau khong hien ra dang text tren trang."""
        tc, pw = row["tc_id"], row["payload"]
        self.as_actor("admin")
        self.visit(FORM_URL)
        self.fill(row["field"], pw)
        field = self.driver.find_element(By.ID, row["field"])
        self.assertEqual(field.get_attribute("type"), "password",
                         "[%s] O mat khau co type='%s' -> mat khau hien ro" % (tc, field.get_attribute("type")))
        self.assertIn(field.get_attribute("autocomplete"), ("new-password", "off"),
                      "[%s] autocomplete='%s' -> trinh duyet co the tu dien mat khau cu"
                      % (tc, field.get_attribute("autocomplete")))
        self.fill("id_firstname", "NF")      # roi khoi o mat khau
        self.assertNotIn(pw, self.page_text(), "[%s] Mat khau hien dang text tren man hinh" % tc)

    def run_post_method(self, row):
        """Form gui bang POST -> mat khau khong xuat hien tren URL / lich su trinh duyet / log server"""
        tc, pw = row["tc_id"], row["payload"]
        self.as_actor("admin")
        self.visit(FORM_URL)
        method = self.driver.execute_script("return document.getElementById('id_submitbutton').form.method;")
        self.assertEqual((method or "").lower(), "post",
                         "[%s] Form Add a new user khong dung POST" % tc)
        values = self.new_user_values()
        values[row["field"]] = pw
        self.submit_user_form(values)
        try:
            self.check_created(row, values)
            self.assertNotIn(pw, self.driver.current_url, "[%s] Mat khau nam tren URL" % tc)
        finally:
            self.cleanup_user(values["id_email"])

    def run_no_echo(self, row):
        """Submit that bai (username trung) -> Moodle hien lai form; mat khau KHONG duoc gui nguoc
        lai trong HTML (OWASP: khong dien san / tra ve mat khau cho trinh duyet)."""
        tc, pw = row["tc_id"], row["payload"]
        self.as_actor("admin")
        values = self.new_user_values()
        values["id_username"] = DUP_USER["username"]
        values[row["field"]] = pw
        self.visit(FORM_URL)
        self.submit_user_form(values)
        self.verify_expected(row["expected_result"], tc)
        source = self.driver.page_source
        pos = source.find(pw)
        try:
            self.assertEqual(pos, -1, "[%s] Mat khau vua nhap bi tra ve trong HTML cua trang: ...%s..."
                             % (tc, source[max(0, pos - 80):pos + len(pw) + 5].strip() if pos >= 0 else ""))
        finally:
            self.check_created(row, values)

    # ================== NF-002-02 / 05: XSS + SQL injection ==================
    def run_create(self, row):
        """Tao user voi 1 o chua payload, roi mo cac trang hien thi du lieu do:
        Browse list of users, Profile, form Edit. Tren moi trang kiem tra:
          - khong co alert NFXSS nao bat len, khong co phan tu/thuoc tinh su kien bi chen vao DOM (XSS)
          - khong co loi CSDL (SQLi); voi SQLi: gia tri luu nguyen van, admin van binh thuong
        """
        tc, nfr, field, payload = row["tc_id"], row["nfr"].strip(), row["field"], row["payload"]
        self.as_actor("admin")
        values = self.new_user_values()
        values[field] = payload
        self.visit(FORM_URL)
        self.submit_user_form(values)
        try:
            self.check_page_safe(tc, "sau khi bam Create user")
            if not self.driver.title.startswith("Browse list of users"):
                # form bi tu choi -> doc thong bao loi tai o TRUOC khi check_created chuyen trang
                actual = self.field_error(field.replace("id_", "", 1))
                print("   loi tai o %s: %r" % (field, actual))
                for part in self.parts(row["expected_result"]):
                    self.assertIn(part, actual, "[%s] Loi tai o %s mong doi '%s', thuc te '%s'"
                                  % (tc, field, part, actual))
            created = self.check_created(row, values)
            if not created:
                return

            seen_text = ""
            user_row, user_id = self.find_user(values["id_email"])
            self.check_page_safe(tc, "Browse list of users")
            seen_text += user_row.text + "\n"
            self.visit(PROFILE_URL % user_id)
            self.check_page_safe(tc, "Profile")
            seen_text += self.page_text() + "\n"
            self.visit(EDIT_URL % user_id)
            self.check_page_safe(tc, "Edit profile")
            stored = self.driver.execute_script(
                "var e = document.getElementById(arguments[0]); return e ? e.value : null;", field)
            print("   gia tri luu trong CSDL (form Edit): %r" % stored)

            for part in self.parts(row["expected_result"]):
                self.assertIn(part, seen_text, "[%s] Khong thay '%s' tren Browse list / Profile" % (tc, part))
            if nfr == "sqli":
                self.assertEqual(stored, payload, "[%s] Chuoi SQL khong duoc luu nguyen van: %r" % (tc, stored))
                self.check_admin_intact(tc)
        finally:
            self.cleanup_user(values["id_email"])

    def check_page_safe(self, tc, where):
        """Kiem tra trang hien tai: khong co alert XSS, khong co phan tu bi chen, khong loi CSDL"""
        time.sleep(1)                      # cho onload/onerror (neu co) kip chay
        self.collect_alert()
        fired = [a for a in self.alerts if XSS_MARKER in a]
        self.assertFalse(fired, "[%s] Script bi thuc thi (alert) tai %s: %s" % (tc, where, fired))
        injected = self.driver.execute_script("""
            var m = arguments[0], bad = [];
            document.querySelectorAll('script').forEach(function (s) {
                if (s.textContent.trim().indexOf("alert('" + m) === 0) bad.push('<script>' + s.textContent.trim());
            });
            document.querySelectorAll('*').forEach(function (el) {
                for (var i = 0; i < el.attributes.length; i++) {
                    var a = el.attributes[i];
                    if (/^on/i.test(a.name) && a.value.indexOf(m) >= 0) bad.push('<' + el.tagName + ' ' + a.name + '="' + a.value + '">');
                }
            });
            return bad;""", XSS_MARKER)
        self.assertFalse(injected, "[%s] Phan tu HTML/thuoc tinh su kien bi chen vao trang %s: %s"
                         % (tc, where, injected))
        source = self.driver.page_source.lower()
        errors = [e for e in DB_ERRORS if e in source]
        self.assertFalse(errors, "[%s] Trang %s co loi CSDL: %s" % (tc, where, errors))

    def check_admin_intact(self, tc):
        """Sau SQLi: bang user van doc duoc, tai khoan admin van ton tai va khong bi suspend"""
        self.visit(USER_LIST_URL)
        admin_row = self.find_user_row("admin@example.com")
        self.assertIsNotNone(admin_row, "[%s] Khong con thay tai khoan admin trong Browse list of users" % tc)
        self.assertNotIn("Suspended", admin_row.text, "[%s] Tai khoan admin bi suspend" % tc)

    # ================== NF-002-03: phan quyen ==================
    def run_open_url(self, row):
        tc, actor = row["tc_id"], row["actor"].strip()
        if actor == "logged_out":
            return self.run_back_after_logout(row)
        self.as_actor(actor)
        self.visit(row["payload"])
        print("   trang nhan duoc: %s | %s" % (self.driver.title, self.driver.current_url))
        self.assertFalse(self.driver.find_elements(By.ID, "id_submitbutton"),
                         "[%s] '%s' van mo duoc form Add a new user" % (tc, actor))
        self.assertFalse(self.find_user_row("admin@example.com", reload=False),
                         "[%s] '%s' van xem duoc danh sach user" % (tc, actor))
        self.verify_expected(row["expected_result"], tc)

    def run_back_after_logout(self, row):
        """Admin mo form -> logout -> bam Back. Neu trinh duyet con hien form (cache) thi thu submit:
        server phai tu choi (phien da huy) va khong tao user."""
        tc = row["tc_id"]
        self.as_actor("admin")
        self.visit(FORM_URL)
        self.logout()
        self.actor = "anonymous"
        self.driver.back()
        time.sleep(1)
        values = self.new_user_values()
        if self.driver.find_elements(By.ID, "id_submitbutton"):
            print("   nut Back van hien form (cache trinh duyet) -> thu submit form cu")
            # trang lay tu cache: o mat khau (passwordunmask) khong tuong tac duoc -> gan value bang JS
            self.driver.execute_script(
                "var v = arguments[0]; for (var id in v) { var e = document.getElementById(id); if (e) e.value = v[id]; }"
                "document.getElementById('id_submitbutton').click();", values)
            time.sleep(2)
            self.collect_alert()
        else:
            self.visit(self.driver.current_url)
        print("   trang nhan duoc: %s | %s" % (self.driver.title, self.driver.current_url))
        self.verify_expected(row["expected_result"], tc)
        self.check_created(row, values)

    # ================== NF-002-04: CSRF / sesskey ==================
    def run_sesskey_tamper(self, row):
        self.submit_with_sesskey(row, lambda: self.set_sesskey(row["payload"]))

    def run_sesskey_remove(self, row):
        self.submit_with_sesskey(row, lambda: self.set_sesskey(None))

    def run_sesskey_old(self, row):
        self.as_actor("admin")
        self.visit(FORM_URL)
        old = self.driver.execute_script(
            "return document.getElementById('id_submitbutton').form.querySelector('input[name=sesskey]').value;")
        self.logout()
        self.login(self.USERNAME, self.PASSWORD)
        print("   sesskey phien cu: %s" % old)
        self.submit_with_sesskey(row, lambda: self.set_sesskey(old))

    def submit_with_sesskey(self, row, tamper):
        tc = row["tc_id"]
        self.as_actor("admin")
        values = self.new_user_values()
        self.visit(FORM_URL)
        self.fill_user_form(values)
        tamper()
        self.click_create()
        print("   trang nhan duoc: %s" % self.driver.title)
        try:
            self.verify_expected(row["expected_result"], tc)
            self.check_created(row, values)
        finally:
            self.cleanup_user(values["id_email"])

    def run_cross_site(self, row):
        """Mo 1 trang HTML 'la' (file://, khac origin) tu dong POST form tao user toi Moodle
        trong khi admin dang dang nhap -> Moodle khong duoc tao user."""
        tc = row["tc_id"]
        self.as_actor("admin")
        values = self.new_user_values()
        fields = {"id": "-1", "course": "1", "_qf__user_editadvanced_form": "1", "auth": "manual",
                  "username": values["id_username"], "newpassword": values["id_newpassword"],
                  "firstname": values["id_firstname"], "lastname": values["id_lastname"],
                  "email": values["id_email"], "submitbutton": "Create user"}
        inputs = "".join('<input type="hidden" name="%s" value="%s">' % kv for kv in fields.items())
        html = ('<html><body><h1>Trang web la</h1><form id="f" method="post" action="%s%s">%s</form>'
                '<script>document.getElementById("f").submit();</script></body></html>'
                % (config.BASE_URL, "/user/editadvanced.php", inputs))
        path = os.path.join(tempfile.gettempdir(), "nf_f002_csrf.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        try:
            self.driver.get("file:///" + path.replace("\\", "/"))
            time.sleep(4)
            print("   trang nhan duoc: %s | %s" % (self.driver.title, self.driver.current_url))
            self.verify_expected(row["expected_result"], tc)
            self.as_actor("admin", force=True)     # cookie co the bi mat -> dang nhap lai de kiem tra
            self.check_created(row, values)
        finally:
            self.cleanup_user(values["id_email"])
            os.remove(path)

    def set_sesskey(self, value):
        self.driver.execute_script(
            "var e = document.getElementById('id_submitbutton').form.querySelector('input[name=sesskey]');"
            "if (arguments[0] === null) { e.remove(); } else { e.value = arguments[0]; }", value)

    # ================== kiem tra user co duoc tao khong ==================
    def check_created(self, row, values):
        """So sanh voi cot expect_created; tra ve True neu user da duoc tao"""
        tc, expect = row["tc_id"], row.get("expect_created", "").strip().lower()
        on_list = self.driver.title.startswith("Browse list of users")
        if expect == "yes":
            errors = "" if on_list else self.form_errors()
            self.assertTrue(on_list, "[%s] User khong duoc tao (trang: %s) %s" % (tc, self.driver.title, errors))
            return True
        if expect == "no":
            if self.actor != "admin":
                self.as_actor("admin", force=True)
            found = self.find_user_row(values["id_email"], reload=True)
            self.assertIsNone(found, "[%s] User %s VAN duoc tao" % (tc, values["id_username"]))
            return False
        return on_list

    def find_user(self, email):
        row = self.find_user_row(email, reload=not self.driver.title.startswith("Browse list of users"))
        self.assertIsNotNone(row, "Khong tim thay user %s trong Browse list of users" % email)
        link = row.find_element(By.CSS_SELECTOR, "a[href*='profile.php?id='], a[href*='user/view.php?id=']")
        return row, re.search(r"id=(\d+)", link.get_attribute("href")).group(1)

    def find_user_row(self, email, reload=True):
        if reload:
            self.visit(USER_LIST_URL)
        rows = self.driver.find_elements(By.XPATH, "//table//tr[.//*[contains(text(), '%s')]]" % email)
        return rows[0] if rows else None

    def cleanup_user(self, email):
        """Xoa user test (neu da duoc tao): admin/user.php?delete=<id>&confirm=md5(<id>)&sesskey=..."""
        if self.actor != "admin":
            self.as_actor("admin", force=True)
        row = self.find_user_row(email)
        if row is None:
            return
        link = row.find_element(By.CSS_SELECTOR, "a[href*='profile.php?id='], a[href*='user/view.php?id=']")
        user_id = re.search(r"id=(\d+)", link.get_attribute("href")).group(1)
        sesskey = self.driver.execute_script("return M.cfg.sesskey;")
        self.visit("%s?delete=%s&confirm=%s&sesskey=%s"
                   % (USER_LIST_URL, user_id, hashlib.md5(user_id.encode()).hexdigest(), sesskey))

    # ================== form Add a new user ==================
    @staticmethod
    def new_user_values():
        n = "%d%03d" % (int(time.time()) % 100000, int(time.time() * 1000) % 1000)
        return {"id_username": "nfsec%s" % n, "id_newpassword": DEFAULT_PASSWORD,
                "id_firstname": "NF", "id_lastname": "Security", "id_email": "nfsec%s@example.com" % n}

    def submit_user_form(self, values):
        self.fill_user_form(values)
        self.click_create()

    def fill_user_form(self, values):
        self.expand_all_sections()
        for element_id, text in values.items():
            if element_id == "id_description_editor":
                # go bo TinyMCE truoc (editor tu loc HTML phia trinh duyet) -> payload goi THANG len server,
                # giong ke tan cong gui request bang tool, de kiem tra server co loc hay khong
                self.driver.execute_script(
                    "var id = arguments[0]; if (window.tinymce && tinymce.get(id)) { tinymce.get(id).remove(); }"
                    "document.getElementById(id).value = arguments[1];", element_id, text)
            else:
                self.fill(element_id, text)

    def click_create(self):
        self.safe_click(self.driver.find_element(By.ID, "id_submitbutton"))
        time.sleep(1)
        self.collect_alert()

    def expand_all_sections(self):
        links = self.driver.find_elements(By.CSS_SELECTOR, "a.collapseexpand")
        if links and "Expand" in links[0].text:
            self.driver.execute_script("arguments[0].click();", links[0])

    def fill(self, element_id, text):
        if element_id == "id_newpassword":
            self.open_password_editor()
        el = self.driver.find_element(By.ID, element_id)
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        el.clear()
        if text:
            el.send_keys(text)

    def open_password_editor(self):
        """O mat khau Moodle (passwordunmask) an cho toi khi bam vao vung 'Click to enter text'"""
        def opened(driver):
            if driver.find_element(By.ID, "id_newpassword").is_displayed():
                return True
            for link in driver.find_elements(By.CSS_SELECTOR, '[data-passwordunmask="edit"]'):
                if link.is_displayed():
                    self.safe_click(link)
            return False
        WebDriverWait(self.driver, 15, 0.5).until(opened)

    def safe_click(self, element):
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)

    def form_errors(self):
        errors = self.driver.execute_script(
            "return Array.from(document.querySelectorAll('.invalid-feedback'))"
            "  .map(e => e.id + ': ' + e.innerText.trim()).filter(t => !t.endsWith(': '));")
        return ("| Loi tren form: " + "; ".join(errors)) if errors else ""

    # ================== trinh duyet / phien dang nhap ==================
    def visit(self, path):
        """Nhu self.open nhung GHI LAI moi alert (khong bo qua) de phat hien XSS"""
        url = path if path.startswith("http") else config.BASE_URL + path
        for _ in range(3):
            try:
                self.driver.get(url)
                break
            except UnexpectedAlertPresentException as e:
                self.alerts.append(e.alert_text or "")
                self.collect_alert()
        self.collect_alert()

    def collect_alert(self):
        try:
            alert = self.driver.switch_to.alert
            self.alerts.append(alert.text or "")
            print("   !!! hop thoai alert: %r" % alert.text)
            alert.accept()
        except NoAlertPresentException:
            pass

    def as_actor(self, actor, force=False):
        if actor == self.actor and not force:
            return
        if actor == "anonymous":
            self.driver.delete_all_cookies()
        elif actor == "noperm":
            self.driver.delete_all_cookies()
            self.login(NOPERM_USER["username"], NOPERM_USER["password"])
        else:
            self.driver.delete_all_cookies()
            self.login(self.USERNAME, self.PASSWORD)
        self.actor = actor

    def logout(self):
        sesskey = self.driver.execute_script("return (window.M && M.cfg) ? M.cfg.sesskey : '';")
        self.visit("/login/logout.php?sesskey=%s" % sesskey)

    def prepare_users(self):
        """Tien dieu kien: user thuong f002_noperm (NF-002-03) va user trung dupuser041 (NF-002-01c).
        Da co thi Moodle bao trung -> bo qua."""
        self.as_actor("admin")
        for u in (NOPERM_USER, DUP_USER):
            self.visit(FORM_URL)
            self.submit_user_form({"id_username": u["username"], "id_newpassword": u.get("password", DEFAULT_PASSWORD),
                                   "id_firstname": "F002", "id_lastname": "Precondition", "id_email": u["email"]})

    @staticmethod
    def parts(expected):
        return [p.strip() for p in (expected or "").split("|") if p.strip()]


if __name__ == "__main__":
    unittest.main(verbosity=2)
