"""F002 - Add New User  |  Tester: Bui Thi Ngoc Huyen
Level 1: data-driven - data/F002_add_new_user.csv (moi dong = 1 test case cua Project 2)
Chay:  python level1/test_F002_add_new_user.py

Cot trong file data:
  tc_id, tc_name          : ma + ten test case (dong bat dau bang # se bi bo qua)
  login_as                : trong = admin | noperm = user khong co quyen tao user (TC-002-058)
  username ... phone2     : gia tri nhap vao o tuong ung (o trong = khong nhap)
  suspended, create_password : yes/no
  picture                 : file anh can upload, nhieu file cach nhau boi ";" (nam trong data/files/)
                            {BIGFILE:201} = file 201 MB sinh tu dong luc chay (khong nop file lon)
  button                  : create = bam "Create user" | none = khong bam (kiem tra ngay tren form)
  expect_created          : yes = user phai duoc tao | no = user KHONG duoc tao | trong = khong kiem tra
  account_status          : active / suspended (kiem tra o dong cua user trong "Browse list of users")
  error_field             : neu co -> expected_result phai nam trong thong bao loi cua o do (id_error_<field>)
  check_field, accepted_length : o (ten cot) co maxlength -> chi duoc nhan dung accepted_length ky tu
  accepted_files          : so file toi da User picture nhan; sau do nut "Add..." phai bi an
  expected_result         : text mong doi; nhieu doan cach nhau boi |
                            {username}, {email} = gia tri thuc te da nhap o dong do

Quy uoc gia tri: {a*99} = "a" lap 99 lan (co the ghep: u{RAND}{a*93}), { *3} = 3 dau cach,
{RAND} = so ngau nhien 5 chu so.

Tien dieu kien (script tu tao neu chua co): dupuser041 / dup-email@example.com,
dupcase048 / duplicate@example.com, f002_noperm (user thuong, khong co quyen tao user).
User tao thanh cong trong moi test case duoc xoa ngay sau khi kiem tra.
"""
import hashlib
import os
import random
import re
import sys
import tempfile
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402
from common.data_reader import data_path, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F002_add_new_user.csv")
FILES_DIR = data_path(__file__, "data", "files")
RESTART_EVERY = 20                      # mo lai trinh duyet sau moi 20 test case
if os.environ.get("HEADLESS"):          # set HEADLESS=1 de chay an trinh duyet
    config.HEADLESS = True

FORM_URL = "/user/editadvanced.php?id=-1"      # Site administration > Users > Add a new user
USER_LIST_URL = "/admin/user.php"              # Browse list of users

# cot trong file data -> id cua o nhap tren form
TEXT_FIELDS = {
    "username": "id_username",
    "new_password": "id_newpassword",
    "first_name": "id_firstname",
    "last_name": "id_lastname",
    "email": "id_email",
    "firstname_phonetic": "id_firstnamephonetic",
    "lastname_phonetic": "id_lastnamephonetic",
    "middle_name": "id_middlename",
    "alternate_name": "id_alternatename",
    "moodlenet_profile": "id_moodlenetprofile",
    "id_number": "id_idnumber",
    "institution": "id_institution",
    "department": "id_department",
    "address": "id_address",
    "phone1": "id_phone1",
    "phone2": "id_phone2",
}
CHECKBOXES = {
    "suspended": "id_suspended",
    "create_password": "id_createpassword",
}
BUTTONS = {
    "create": "id_submitbutton",
    "cancel": "id_cancel",
}

NOPERM_USER = {"username": "f002_noperm", "password": "Test@12345", "email": "f002_noperm@example.com"}
PRECONDITION_USERS = [
    {"username": "dupuser041", "email": "dup-email@example.com"},   # TC-002-048, TC-002-050
    {"username": "dupcase048", "email": "duplicate@example.com"},   # TC-002-055
    NOPERM_USER,                                                    # TC-002-058
]


def parse_cell(value):
    """Nhu common.data_reader.parse_value nhung cho phep ghep nhieu token trong 1 o,
    vd "u{RAND}{a*93}" -> u12345aaaa...(99 ky tu)"""
    if not value:
        return ""
    value = re.sub(r"\{RAND\}", lambda m: str(random.randint(10000, 99999)), value)
    return re.sub(r"\{([^{}*]+)\*(\d+)\}", lambda m: m.group(1) * int(m.group(2)), value)


def is_yes(value):
    return (value or "").strip().lower() in ("yes", "y", "1", "true", "x")


class TestAddNewUser(MoodleBaseTest):
    # dang nhap bang admin (MoodleBaseTest.setUp)

    def test_add_new_user(self):
        self.big_files = []
        try:
            self.prepare_preconditions()
            # chay rieng vai test case:  set TC_FILTER=TC-002-001,TC-002-043  (khop theo tien to)
            only = [x.strip() for x in os.environ.get("TC_FILTER", "").split(",") if x.strip()]
            done = 0
            for row in read_data(DATA_FILE):
                if only and not any(row["tc_id"].startswith(x) for x in only):
                    continue
                if done and done % RESTART_EVERY == 0:
                    self.restart_browser()      # Chrome chay lau de bi crash renderer -> mo lai dinh ky
                done += 1
                with self.subTest(tc_id=row["tc_id"]):
                    print("Running", row["tc_id"], "-", row["tc_name"])
                    try:
                        self.run_test_case(row)
                    except WebDriverException as e:
                        if not self.browser_dead(e):
                            raise
                        # trinh duyet bi crash giua chung (loi moi truong, khong phai ket qua test) -> chay lai 1 lan
                        print("   trinh duyet bi crash, mo lai va chay lai", row["tc_id"])
                        self.restart_browser()
                        self.run_test_case(row)
        finally:
            for path in self.big_files:
                if os.path.exists(path):
                    os.remove(path)

    # ------------------------------------------------------------------
    def run_test_case(self, row):
        if row.get("login_as", "").strip() == "noperm":
            return self.run_no_permission_case(row)

        values = {col: parse_cell(row.get(col, "")) for col in TEXT_FIELDS}
        notes = []          # ghi lai hanh vi thuc te (de doc khi test FAIL)

        self.open(FORM_URL)
        self.expand_all_sections()

        for col, element_id in TEXT_FIELDS.items():
            if row.get(col, "") == "":
                continue
            typed = self.fill(element_id, values[col], is_password=(col == "new_password"))
            if len(typed) != len(values[col]):
                notes.append("o %s chi nhan %d/%d ky tu (maxlength cua trinh duyet)"
                             % (col, len(typed), len(values[col])))
            values[col] = typed      # gia tri that su gui len server

        for col, element_id in CHECKBOXES.items():
            if row.get(col):
                self.set_checkbox_safe(element_id, row[col])

        for f in [p.strip() for p in row.get("picture", "").split(";") if p.strip()]:
            msg = self.upload_picture(self.resolve_file(f))
            if msg:
                notes.append(msg)

        button = row.get("button", "create").strip() or "create"
        if button != "none":
            self.safe_click(self.driver.find_element(By.ID, BUTTONS[button]))

        created = self.driver.title.startswith("Browse list of users")
        email = values["email"]
        try:
            self.check_result(row, values, created, notes)
        finally:
            if created and email:
                self.delete_user_by_email(email)

    def check_result(self, row, values, created, notes):
        tc = row["tc_id"]
        note = (" | Thuc te: " + "; ".join(notes)) if notes else ""
        if not created and self.driver.title.startswith("Error"):
            note += " | Trang loi: " + self.page_text().split("Development")[-1].strip()[:200]
        elif not created:
            form_errors = self.driver.execute_script(
                "return Array.from(document.querySelectorAll('.invalid-feedback, .error'))"
                "  .map(e => (e.id || '') + ': ' + e.innerText.trim()).filter(t => !t.endsWith(': '));")
            if form_errors:
                note += " | Loi tren form: " + "; ".join(form_errors)

        expected = row.get("expected_result", "")
        expected = expected.replace("{username}", values["username"]).replace("{email}", values["email"])
        field = row.get("error_field", "").strip()
        for part in [p.strip() for p in expected.split("|") if p.strip()]:
            if field:
                actual = self.field_error(field)
                self.assertIn(part, actual, "[%s] Loi tai o '%s' mong doi: '%s', thuc te: '%s'%s"
                              % (tc, field, part, actual, note))
            else:
                self.assertTrue(part in self.page_text(), "[%s] Khong thay text mong doi: '%s' (trang: %s)%s"
                                % (tc, part, self.driver.title, note))

        # o co maxlength: chi nhan dung N ky tu (khong cho nhap vuot gioi han)
        check_col = row.get("check_field", "").strip()
        accepted_length = row.get("accepted_length", "").strip()
        if check_col and accepted_length:
            self.assertEqual(len(values[check_col]), int(accepted_length),
                             "[%s] O %s nhan %d ky tu, mong doi chi nhan %s ky tu"
                             % (tc, check_col, len(values[check_col]), accepted_length))

        # User picture: chi nhan toi da N file, dat gioi han thi nut "Add..." bi an
        accepted_files = row.get("accepted_files", "").strip()
        if accepted_files:
            count = self.driver.execute_script(
                "return document.querySelectorAll('.filemanager .fp-filename').length;")
            self.assertEqual(count, int(accepted_files), "[%s] User picture co %d file, mong doi %s%s"
                             % (tc, count, accepted_files, note))
            self.assertFalse(self.add_file_button_visible(),
                             "[%s] Nut 'Add...' van hien khi da dat so file toi da" % tc)

        expect_created = row.get("expect_created", "").strip().lower()
        if expect_created == "yes":
            self.assertTrue(created, "[%s] User khong duoc tao (trang hien tai: %s)%s"
                            % (tc, self.driver.title, note))
            user_row = self.find_user_row(values["email"])
            self.assertIsNotNone(user_row, "[%s] Khong thay user %s trong Browse list of users"
                                 % (tc, values["email"]))
            status = row.get("account_status", "").strip().lower()
            if status == "suspended":
                self.assertIn("Suspended", user_row.text, "[%s] User khong o trang thai Suspended" % tc)
            elif status == "active":
                self.assertNotIn("Suspended", user_row.text, "[%s] User bi Suspended" % tc)
        elif expect_created == "no":
            self.assertFalse(created, "[%s] User VAN duoc tao trong khi mong doi khong tao%s" % (tc, note))

    def run_no_permission_case(self, row):
        """TC-002-058: user khong co quyen moodle/user:create mo trang Add a new user"""
        self.logout()
        self.login(NOPERM_USER["username"], NOPERM_USER["password"])
        try:
            self.open(FORM_URL)
            self.assertFalse(self.driver.find_elements(By.ID, "id_submitbutton"),
                             "[%s] User khong co quyen van mo duoc form Add a new user" % row["tc_id"])
            self.verify_expected(row["expected_result"], row["tc_id"])
        finally:
            self.logout()
            self.login(self.USERNAME, self.PASSWORD)

    # ---------------- trinh duyet ----------------
    @staticmethod
    def browser_dead(error):
        msg = str(error).lower()
        return isinstance(error, InvalidSessionIdException) or "disconnected" in msg or "no such window" in msg

    def restart_browser(self):
        try:
            self.driver.quit()
        except Exception:
            pass
        self.driver = create_driver()
        self.login(self.USERNAME, self.PASSWORD)

    # ---------------- tien dieu kien ----------------
    def prepare_preconditions(self):
        """Tao cac user can co san (neu da ton tai thi Moodle bao loi trung -> bo qua)"""
        for u in PRECONDITION_USERS:
            self.open(FORM_URL)
            self.fill("id_username", u["username"])
            self.fill("id_newpassword", u.get("password", "Test@12345"), is_password=True)
            self.fill("id_firstname", "F002")
            self.fill("id_lastname", "Precondition")
            self.fill("id_email", u["email"])
            self.safe_click(self.driver.find_element(By.ID, "id_submitbutton"))

    # ---------------- thao tac form ----------------
    def expand_all_sections(self):
        """Mo cac phan dang thu gon (Optional, User picture, Additional names...)"""
        links = self.driver.find_elements(By.CSS_SELECTOR, "a.collapseexpand")
        if links and "Expand" in links[0].text:
            self.driver.execute_script("arguments[0].click();", links[0])

    def safe_click(self, element):
        """Footer co dinh cua theme co the che nut -> cuon nut ra giua man hinh, neu van bi che thi click bang JS"""
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)

    def fill(self, element_id, text, is_password=False):
        """Go text vao o, tra ve gia tri thuc te o do nhan (trinh duyet co the cat theo maxlength)"""
        if is_password:
            for link in self.driver.find_elements(By.CSS_SELECTOR, '[data-passwordunmask="edit"]'):
                if link.is_displayed():
                    self.safe_click(link)
        el = self.driver.find_element(By.ID, element_id)
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        el.clear()
        if text:
            el.send_keys(text)
        return el.get_attribute("value")

    def set_checkbox_safe(self, element_id, value):
        el = self.driver.find_element(By.ID, element_id)
        if el.is_selected() != is_yes(value):
            self.safe_click(el)

    # ---------------- upload anh dai dien ----------------
    def resolve_file(self, name):
        m = re.fullmatch(r"\{BIGFILE:(\d+)\}", name)
        if not m:
            return os.path.join(FILES_DIR, name)
        # file lon sinh luc chay (khong dua vao bai nop) - sparse file nen tao rat nhanh
        size_mb = int(m.group(1))
        path = os.path.join(tempfile.gettempdir(), "f002_big_%dMB.png" % size_mb)
        if not os.path.exists(path) or os.path.getsize(path) != size_mb * 1024 * 1024:
            with open(path, "wb") as f:
                f.seek(size_mb * 1024 * 1024 - 1)
                f.write(b"\0")
        self.big_files.append(path)
        return path

    def add_file_button_visible(self):
        return self.driver.execute_script(
            "var a = document.querySelector('.fp-btn-add'); return !!(a && a.offsetParent !== null);")

    def upload_picture(self, path):
        """Upload 1 file qua File picker > Upload a file.
        Tra ve mo ta hanh vi bat thuong (neu co), loi hien trong dialog van nam tren trang de kiem tra."""
        wait = WebDriverWait(self.driver, 30)
        try:
            wait.until(lambda d: d.execute_script(
                "var f = document.querySelector('.filemanager'); return f && f.classList.contains('fm-loaded');"))
        except Exception:
            pass
        time.sleep(1)
        if not self.add_file_button_visible():
            return "nut 'Add...' cua User picture bi an (da dat maximum number of files) -> khong the them %s" \
                   % os.path.basename(path)
        self.safe_click(self.driver.find_element(By.CSS_SELECTOR, ".fp-btn-add a, .fp-btn-add"))
        repo = wait.until(lambda d: d.find_element(
            By.XPATH, "//span[@class='fp-repo-name' and text()='Upload a file']/.."))
        self.driver.execute_script("arguments[0].click();", repo)
        file_input = wait.until(lambda d: [e for e in d.find_elements(
            By.CSS_SELECTOR, "input[type=file][name=repo_upload_file]") if e.is_displayed()])[-1]
        file_input.send_keys(path)
        upload_btn = [b for b in self.driver.find_elements(By.CSS_SELECTOR, "button.fp-upload-btn") if b.is_displayed()]
        self.safe_click(upload_btn[0])
        # cho den khi: file xuat hien trong o User picture, hoac co dialog bao loi
        WebDriverWait(self.driver, 180).until(lambda d: d.execute_script(
            "var err = Array.from(document.querySelectorAll('.moodle-dialogue'))"
            "  .some(e => e.offsetParent !== null && e.innerText.indexOf('Error') === 0);"
            "var files = document.querySelectorAll('.filemanager .fp-filename');"
            "return err || files.length > 0;"))
        time.sleep(1)
        return ""

    # ---------------- danh sach user / don dep ----------------
    def find_user_row(self, email):
        if not self.driver.title.startswith("Browse list of users"):
            self.open(USER_LIST_URL)
        rows = self.driver.find_elements(By.XPATH, "//table//tr[.//*[contains(text(), '%s')]]" % email)
        return rows[0] if rows else None

    def delete_user_by_email(self, email):
        """Xoa user vua tao: admin/user.php?delete=<id>&confirm=md5(<id>)&sesskey=..."""
        row = self.find_user_row(email)
        if row is None:
            print("   (khong tim thay %s de xoa)" % email)
            return
        link = row.find_element(By.CSS_SELECTOR, "a[href*='profile.php?id='], a[href*='user/view.php?id=']")
        user_id = re.search(r"id=(\d+)", link.get_attribute("href")).group(1)
        sesskey = self.driver.execute_script("return M.cfg.sesskey;")
        self.open("%s?delete=%s&confirm=%s&sesskey=%s"
                  % (USER_LIST_URL, user_id, hashlib.md5(user_id.encode()).hexdigest(), sesskey))

    def logout(self):
        sesskey = self.driver.execute_script("return (window.M && M.cfg) ? M.cfg.sesskey : '';")
        self.open("/login/logout.php?sesskey=%s" % sesskey)


if __name__ == "__main__":
    unittest.main(verbosity=2)
