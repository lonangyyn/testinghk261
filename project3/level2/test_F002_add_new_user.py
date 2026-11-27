"""F002 - Add New User  |  Tester: Bui Thi Ngoc Huyen
Level 2: data-driven + URL va element (locator) cung lay tu file.
Script KHONG ghi cung URL, id, css hay xpath nao - tat ca nam trong 4 file:

  data/F002_add_new_user_pages.csv          name,url,title
      base_url, login, logout, user_list (title = tieu de trang khi tao user thanh cong),
      delete_user, error_page. URL co the chua {sesskey}, {id}, {confirm}.
  data/F002_add_new_user_locators.csv       name,by,value,type
      by   : id | name | css | xpath | link | tag
      type : text | password | checkbox | select | filepicker | button | element
             - text/password/checkbox/select/filepicker: o nhap, dien theo cot cung ten trong file data
               (dien theo thu tu dong trong file locators)
             - button : nut bam (dung o cot click / absent_element)
             - element: element phu ma script can (o loi, file picker, bang user, form login...)
      value co the chua {email} (vd user_row) - script thay bang gia tri thuc te.
  data/F002_add_new_user_data.csv           moi dong = 1 test case cua Project 2
  data/F002_add_new_user_preconditions.csv  user can co san truoc khi chay (script tu tao)

Cot trong file data:
  tc_id, tc_name          : ma + ten test case (dong bat dau bang # se bi bo qua)
  login_as                : trong = admin | <username> = dang nhap bang user trong file preconditions
  url                     : trang mo dau tien (form Add a new user)
  <ten locator>           : gia tri nhap vao o do (o trong = khong nhap, {EMPTY} = xoa trang)
                            checkbox: yes/no | filepicker: ten file trong level2/data/files, nhieu file
                            cach nhau boi ";" - {BIGFILE:201} = file 201 MB sinh luc chay
  click                   : ten locator cua nut can bam | none = khong bam
  expect_created          : yes / no / trong (khong kiem tra)
  account_status          : active / suspended (kiem tra dong cua user trong trang user_list)
  error_field             : ten locator o loi -> expected_result phai nam trong o loi do
  check_field, accepted_length : o (ten locator) co maxlength -> chi duoc nhan dung N ky tu
  accepted_files          : so file toi da o filepicker nhan; sau do picture_add_button phai bi an
  absent_element          : ten locator KHONG duoc xuat hien tren trang (vd nut create khi khong co quyen)
  expected_result         : text mong doi; nhieu doan cach nhau boi | ; {username}, {email} = gia tri da nhap

Quy uoc gia tri: {a*99} = "a" lap 99 lan (ghep duoc: u{RAND}{a*93}), { *3} = 3 dau cach,
{RAND} = so ngau nhien 5 chu so.
Tai khoan admin lay tu config.py. User tao thanh cong duoc xoa ngay sau moi test case.

Chay:  python level2/test_F002_add_new_user.py
       set TC_FILTER=TC-002-001,TC-002-043   (chi chay vai test case, khop theo tien to)
       set HEADLESS=1                        (chay an trinh duyet)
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
from selenium.webdriver.support.ui import Select, WebDriverWait  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402
from common.data_reader import BY_MAP, data_path, read_csv, read_csv_raw  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F002_add_new_user_data.csv")
LOCATOR_FILE = data_path(__file__, "data", "F002_add_new_user_locators.csv")
PAGE_FILE = data_path(__file__, "data", "F002_add_new_user_pages.csv")
PRECONDITION_FILE = data_path(__file__, "data", "F002_add_new_user_preconditions.csv")
FILES_DIR = data_path(__file__, "data", "files")
if os.environ.get("HEADLESS"):
    config.HEADLESS = True

RESTART_EVERY = 20                      # mo lai trinh duyet sau moi 20 test case
INPUT_TYPES = ("text", "password", "checkbox", "select", "filepicker")
BY_MAP_L2 = dict(BY_MAP, tag=By.TAG_NAME)


# ---------------- doc file cau hinh ----------------
def load_locators(path):
    """name -> {"by", "value", "type"}; giu thu tu dong trong file (thu tu dien form)"""
    locators = {}
    for row in read_csv_raw(path):
        locators[row["name"].strip()] = {
            "by": BY_MAP_L2[row["by"].strip().lower()],
            "value": row["value"],
            "type": (row.get("type") or "element").strip().lower(),
        }
    return locators


def load_pages(path):
    return {r["name"].strip(): {"url": r.get("url", "").strip(), "title": r.get("title", "").strip()}
            for r in read_csv_raw(path)}


LOCATORS = load_locators(LOCATOR_FILE)
PAGES = load_pages(PAGE_FILE)
PRECONDITIONS = read_csv(PRECONDITION_FILE)


def parse_cell(value):
    """{EMPTY} -> "" ; {RAND} -> so ngau nhien ; {a*99} -> "a" x 99 (ghep duoc nhieu token trong 1 o)"""
    if not value or value == "{EMPTY}":
        return ""
    value = re.sub(r"\{RAND\}", lambda m: str(random.randint(10000, 99999)), value)
    return re.sub(r"\{([^{}*]+)\*(\d+)\}", lambda m: m.group(1) * int(m.group(2)), value)


def is_yes(value):
    return (value or "").strip().lower() in ("yes", "y", "1", "true", "x")


class TestAddNewUserLevel2(MoodleBaseTest):
    USERNAME = config.ADMIN_USER
    PASSWORD = config.ADMIN_PASS

    def test_add_new_user_level2(self):
        self.big_files = []
        try:
            self.prepare_preconditions()
            only = [x.strip() for x in os.environ.get("TC_FILTER", "").split(",") if x.strip()]
            done = 0
            for row in read_csv(DATA_FILE):
                if only and not any(row["tc_id"].startswith(x) for x in only):
                    continue
                if done and done % RESTART_EVERY == 0:
                    self.restart_browser()      # Chrome chay lau de bi crash renderer -> mo lai dinh ky
                done += 1
                self.ensure_browser_alive()
                with self.subTest(tc_id=row["tc_id"]):
                    print("Running", row["tc_id"], "-", row["tc_name"], flush=True)
                    try:
                        self.run_test_case(row)
                    except WebDriverException as e:
                        if not self.browser_dead(e):
                            raise
                        # trinh duyet crash giua chung (loi moi truong, khong phai ket qua test) -> chay lai 1 lan
                        print("   trinh duyet bi crash, mo lai va chay lai", row["tc_id"], flush=True)
                        self.restart_browser()
                        self.run_test_case(row)
        finally:
            for path in self.big_files:
                if os.path.exists(path):
                    os.remove(path)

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

    def ensure_browser_alive(self):
        """Neu Chrome bi crash o test case truoc -> mo trinh duyet moi va login lai,
        de 1 lan crash khong lam hong tat ca test case phia sau"""
        try:
            self.driver.title
            return
        except WebDriverException:
            print("   (trinh duyet bi dong/crash -> mo lai)", flush=True)
        try:
            self.driver.quit()
        except Exception:
            pass
        self.driver = create_driver()
        self.login(self.USERNAME, self.PASSWORD)

    # ---------------- locator / page helpers ----------------
    def loc(self, name, **params):
        """(By, value) cua locator, thay {email}... trong value neu co"""
        item = LOCATORS[name]
        value = item["value"]
        for k, v in params.items():
            value = value.replace("{%s}" % k, v)
        return item["by"], value

    def find(self, name, **params):
        return self.driver.find_element(*self.loc(name, **params))

    def find_all(self, name, **params):
        return self.driver.find_elements(*self.loc(name, **params))

    def find_now(self, name, **params):
        """Nhu find_all nhung khong cho implicit wait - dung cho element co the khong co tren trang
        (trang da tai xong roi), tranh moi lan mat IMPLICIT_WAIT giay"""
        self.driver.implicitly_wait(0)
        try:
            return self.find_all(name, **params)
        finally:
            self.driver.implicitly_wait(config.IMPLICIT_WAIT)

    def css_of(self, name):
        """Mot so kiem tra chay bang JS can selector dang css"""
        by, value = self.loc(name)
        assert by == By.CSS_SELECTOR, "Locator %s phai dung by=css" % name
        return value

    def page_url(self, name, **params):
        url = PAGES[name]["url"]
        for k, v in params.items():
            url = url.replace("{%s}" % k, v)
        return url

    def on_page(self, name):
        title = PAGES[name]["title"]
        return bool(title) and self.driver.title.startswith(title)

    # ghi de MoodleBaseTest.open / login de dung base_url va locator trong file
    def open(self, path):
        base = PAGES.get("base_url", {}).get("url") or config.BASE_URL
        super().open(path if path.startswith("http") else base.rstrip("/") + path)

    def login(self, username, password):
        self.open(self.page_url("login"))
        self.fill("login_username", username)
        self.fill("login_password", password)
        self.safe_click(self.find("login_button"))

    def logout(self):
        self.open(self.page_url("logout", sesskey=self.sesskey()))

    def sesskey(self):
        return self.driver.execute_script("return (window.M && M.cfg) ? M.cfg.sesskey : '';") or ""

    def page_text(self):
        return self.find("page_body").text

    # ---------------- chay 1 test case ----------------
    def run_test_case(self, row):
        login_as = row.get("login_as", "").strip()
        if not login_as:
            return self.run_form(row)
        account = next((p for p in PRECONDITIONS if p["username"] == login_as), None)
        self.assertIsNotNone(account, "[%s] Khong co user %s trong file preconditions" % (row["tc_id"], login_as))
        self.logout()
        self.login(account["username"], account["new_password"])
        try:
            self.run_form(row)
        finally:
            self.logout()
            self.login(self.USERNAME, self.PASSWORD)

    def run_form(self, row):
        notes = []                       # hanh vi thuc te, in ra khi test FAIL
        values = self.fill_form(row, notes)

        click = row.get("click", "").strip()
        if click and click != "none":
            self.safe_click(self.find(click))

        created = self.on_page("user_list")
        try:
            self.check_result(row, values, created, notes)
        finally:
            if created and values.get("email"):
                self.delete_user_by_email(values["email"])

    def fill_form(self, row, notes, expand=True):
        """Mo row["url"], dien moi cot co ten trung voi locator kieu o nhap.
        Tra ve gia tri that su o input nhan (trinh duyet co the cat theo maxlength)."""
        self.open(row["url"])
        if expand:
            self.expand_all_sections()
        values = {}
        for name, item in LOCATORS.items():
            raw = row.get(name, "")
            if item["type"] not in INPUT_TYPES or raw is None or raw == "":
                continue
            kind = item["type"]
            if kind in ("text", "password"):
                wanted = parse_cell(raw)
                typed = self.fill(name, wanted)
                if len(typed) != len(wanted):
                    notes.append("o %s chi nhan %d/%d ky tu (maxlength cua trinh duyet)"
                                 % (name, len(typed), len(wanted)))
                values[name] = typed
            elif kind == "checkbox":
                el = self.find(name)
                if el.is_selected() != is_yes(raw):
                    self.safe_click(el)
            elif kind == "select":
                Select(self.find(name)).select_by_visible_text(parse_cell(raw))
            elif kind == "filepicker":
                for f in [p.strip() for p in raw.split(";") if p.strip()]:
                    msg = self.upload_picture(self.resolve_file(f))
                    if msg:
                        notes.append(msg)
        return values

    def check_result(self, row, values, created, notes):
        tc = row["tc_id"]
        note = (" | Thuc te: " + "; ".join(notes)) if notes else ""
        if not created and self.on_page("error_page"):
            note += " | Trang loi: " + self.page_text().split("Development")[-1].strip()[:200]

        expected = row.get("expected_result", "")
        for key in ("username", "email"):
            expected = expected.replace("{%s}" % key, values.get(key, ""))
        error_loc = row.get("error_field", "").strip()
        for part in [p.strip() for p in expected.split("|") if p.strip()]:
            if error_loc:
                found = self.find_now(error_loc)
                actual = found[0].text if found else ""
                self.assertIn(part, actual, "[%s] Loi tai '%s' mong doi: '%s', thuc te: '%s'%s"
                              % (tc, error_loc, part, actual, note))
            else:
                self.assertTrue(part in self.page_text(), "[%s] Khong thay text mong doi: '%s' (trang: %s)%s"
                                % (tc, part, self.driver.title, note))

        absent = row.get("absent_element", "").strip()
        if absent:
            self.assertFalse(self.find_now(absent),"[%s] '%s' van xuat hien tren trang" % (tc, absent))

        check_col = row.get("check_field", "").strip()
        accepted_length = row.get("accepted_length", "").strip()
        if check_col and accepted_length:
            self.assertEqual(len(values.get(check_col, "")), int(accepted_length),
                             "[%s] O %s nhan %d ky tu, mong doi chi nhan %s ky tu"
                             % (tc, check_col, len(values.get(check_col, "")), accepted_length))

        accepted_files = row.get("accepted_files", "").strip()
        if accepted_files:
            count = len(self.find_now("picture_files"))
            self.assertEqual(count, int(accepted_files), "[%s] O picture co %d file, mong doi %s%s"
                             % (tc, count, accepted_files, note))
            self.assertFalse(self.add_file_button_visible(),
                             "[%s] Nut 'Add...' van hien khi da dat so file toi da" % tc)

        expect_created = row.get("expect_created", "").strip().lower()
        if expect_created == "yes":
            self.assertTrue(created, "[%s] User khong duoc tao (trang hien tai: %s)%s"
                            % (tc, self.driver.title, note))
            user_row = self.find_user_row(values.get("email", ""))
            self.assertIsNotNone(user_row, "[%s] Khong thay user %s trong danh sach user"
                                 % (tc, values.get("email", "")))
            status = row.get("account_status", "").strip().lower()
            if status == "suspended":
                self.assertIn("Suspended", user_row.text, "[%s] User khong o trang thai Suspended" % tc)
            elif status == "active":
                self.assertNotIn("Suspended", user_row.text, "[%s] User bi Suspended" % tc)
        elif expect_created == "no":
            self.assertFalse(created, "[%s] User VAN duoc tao trong khi mong doi khong tao%s" % (tc, note))

    # ---------------- tien dieu kien ----------------
    def prepare_preconditions(self):
        """Tao cac user trong file preconditions (da ton tai thi Moodle bao trung -> bo qua)"""
        for row in PRECONDITIONS:
            self.fill_form(row, [], expand=False)
            self.safe_click(self.find(row.get("click", "").strip() or "create"))

    # ---------------- thao tac form ----------------
    def expand_all_sections(self):
        links = self.find_all("expand_all")
        if links and "Expand" in links[0].text:
            self.driver.execute_script("arguments[0].click();", links[0])

    def safe_click(self, element):
        """Footer co dinh cua theme co the che nut -> cuon ra giua, van bi che thi click bang JS"""
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)

    def fill(self, name, text):
        """Go text vao o (locator name), tra ve gia tri o do thuc su nhan"""
        if LOCATORS[name]["type"] == "password" and "password_unmask" in LOCATORS:
            for link in self.find_now("password_unmask"):
                if link.is_displayed():
                    self.safe_click(link)
        el = self.find(name)
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        el.clear()
        if text:
            el.send_keys(text)
        return el.get_attribute("value")

    # ---------------- upload anh dai dien ----------------
    def resolve_file(self, name):
        m = re.fullmatch(r"\{BIGFILE:(\d+)\}", name)
        if not m:
            return os.path.join(FILES_DIR, name)
        size_mb = int(m.group(1))       # file lon sinh luc chay (sparse file, khong nop kem bai)
        path = os.path.join(tempfile.gettempdir(), "f002_l2_big_%dMB.png" % size_mb)
        if not os.path.exists(path) or os.path.getsize(path) != size_mb * 1024 * 1024:
            with open(path, "wb") as f:
                f.seek(size_mb * 1024 * 1024 - 1)
                f.write(b"\0")
        self.big_files.append(path)
        return path

    def add_file_button_visible(self):
        return self.driver.execute_script(
            "var a = document.querySelector(arguments[0]); return !!(a && a.offsetParent !== null);",
            self.css_of("picture_add_button"))

    def upload_picture(self, path):
        """File picker > Upload a file. Tra ve mo ta hanh vi bat thuong (neu co)."""
        wait = WebDriverWait(self.driver, 30)
        try:
            wait.until(lambda d: d.execute_script(
                "var f = document.querySelector(arguments[0]); return f && f.classList.contains('fm-loaded');",
                self.css_of("picture")))
        except Exception:
            pass
        time.sleep(1)
        if not self.add_file_button_visible():
            return "nut 'Add...' cua User picture bi an (da dat maximum number of files) -> khong the them %s" \
                   % os.path.basename(path)
        self.safe_click(self.find("picture_add_button"))
        repo = wait.until(lambda d: d.find_element(*self.loc("picture_upload_repo")))
        self.driver.execute_script("arguments[0].click();", repo)
        file_input = wait.until(lambda d: [e for e in self.find_all("picture_file_input") if e.is_displayed()])[-1]
        file_input.send_keys(path)
        upload_btn = [b for b in self.find_all("picture_upload_button") if b.is_displayed()]
        self.safe_click(upload_btn[0])
        # cho den khi: file xuat hien trong o picture, hoac co dialog bao loi
        WebDriverWait(self.driver, 180).until(lambda d: d.execute_script(
            "var err = Array.from(document.querySelectorAll(arguments[0]))"
            "  .some(e => e.offsetParent !== null && e.innerText.indexOf('Error') === 0);"
            "return err || document.querySelectorAll(arguments[1]).length > 0;",
            self.css_of("picture_error_dialog"), self.css_of("picture_files")))
        time.sleep(1)
        return ""

    # ---------------- danh sach user / don dep ----------------
    def find_user_row(self, email):
        if not self.on_page("user_list"):
            self.open(self.page_url("user_list"))
        rows = self.find_all("user_row", email=email)
        return rows[0] if rows else None

    def delete_user_by_email(self, email):
        row = self.find_user_row(email)
        if row is None:
            print("   (khong tim thay %s de xoa)" % email)
            return
        link = row.find_element(*self.loc("user_profile_link"))
        user_id = re.search(r"id=(\d+)", link.get_attribute("href")).group(1)
        self.open(self.page_url("delete_user", id=user_id,
                                confirm=hashlib.md5(user_id.encode()).hexdigest(), sesskey=self.sesskey()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
