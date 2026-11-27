"""F004 Create Quiz, Level 2: URL va locator doc tu hai file CSV.

Chay tu project3: python run_all.py level2 F004
"""
import os
import sys
import unittest
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    NoAlertPresentException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, parse_value, read_data, read_locators  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F004_create_quiz_data.csv")
LOCATOR_FILE = data_path(__file__, "data", "F004_create_quiz_locators.csv")
WAIT_TIMEOUT = 20
CLICK_TIMEOUT = 10
POLL_INTERVAL = 0.25
DATE_PARTS = ("year", "month", "day", "hour", "minute")
DATE_FORMAT = "%d/%m/%Y %H:%M"

CLICK_TARGET = """
const [control, isCheckbox] = arguments;
const candidates = isCheckbox ? [control, ...(control.labels || [])] : [control];
let reason = "phan tu chua hien trong vung nhin";
for (const candidate of candidates) {
    const style = getComputedStyle(candidate);
    if (!candidate.getClientRects().length || style.visibility !== "visible" || style.opacity === "0") {
        continue;
    }
    candidate.scrollIntoView({block: "center", inline: "nearest", behavior: "instant"});
    const rect = candidate.getClientRects()[0];
    if (!rect) continue;
    const left = Math.max(0, rect.left);
    const right = Math.min(window.innerWidth, rect.right);
    const top = Math.max(0, rect.top);
    const bottom = Math.min(window.innerHeight, rect.bottom);
    if (right <= left || bottom <= top) continue;
    const x = Math.floor((left + right) / 2);
    const y = Math.floor((top + bottom) / 2);
    const hit = document.elementFromPoint(x, y);
    if (hit && candidate.contains(hit)) return [candidate, ""];
    if (hit) {
        const id = hit.id ? "#" + hit.id : "";
        const classes = Array.from(hit.classList, name => "." + name).join("");
        reason = "diem bam dang bi che boi " + hit.localName + id + classes;
    }
}
return [null, reason];
"""

QUIZ_LINKS_SCRIPT = """
const [links, nameSelector, hiddenSelector] = arguments;
return links.map(link => {
    const name = (link.querySelector(nameSelector) || link).cloneNode(true);
    name.querySelectorAll(hiddenSelector).forEach(el => el.remove());
    return [link.href, name.textContent.trim()];
});
"""


class TestCreateQuizLevel2(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def setUp(self):
        self.locators = read_locators(LOCATOR_FILE)
        self.rows = read_data(DATA_FILE)
        if not self.rows:
            self.skipTest("Khong co testcase trong CSV Level 2.")
        for row in self.rows:
            missing = [key for key in ("url", "login_url", "form_url") if not row.get(key)]
            if missing:
                raise ValueError(
                    f"{DATA_FILE}: thieu cot hoac gia tri {', '.join(missing)} "
                    f"tai {row.get('tc_id', '?')}. "
                    "Hay chep ca hai file CSV trong level2/data tu cung goi voi script."
                )
        self.use_row(self.rows[0])
        for key in ("login_errors", "login_username", "login_password", "login_button", "logout"):
            self.locator(key)
        try:
            super().setUp()
        except Exception:
            if hasattr(self, "driver"):
                self.addCleanup(self.driver.quit)
            raise

    def use_row(self, row):
        self.row = row
        self.course_url = row["url"].format(course_id=config.COURSE_ID_SHARED)
        course_ids = parse_qs(urlsplit(self.course_url).query).get("id", [])
        if len(course_ids) != 1 or not course_ids[0].isdigit():
            raise ValueError("Cot url phai chua mot course id hop le.")
        self.course_id = course_ids[0]

    def url(self, key, **values):
        template = self.row.get(key)
        if not template:
            raise ValueError(
                f"{DATA_FILE}: thieu URL {key} tai {self.row.get('tc_id', '?')}. "
                "Cap nhat file du lieu CSV di kem script Level 2."
            )
        return template.format(course_id=self.course_id, **values)

    def locator(self, key):
        if key not in self.locators:
            raise ValueError(
                f"{LOCATOR_FILE}: thieu locator {key}. "
                "Cap nhat file locators CSV di kem script Level 2."
            )
        item = self.locators[key]
        return item["by"], item["value"].format(course_id=self.course_id)

    def create_wait(self, timeout):
        return WebDriverWait(
            self.driver,
            timeout,
            poll_frequency=POLL_INTERVAL,
            ignored_exceptions=(StaleElementReferenceException,),
        )

    def until(self, condition, description):
        try:
            return self.create_wait(WAIT_TIMEOUT).until(condition)
        except TimeoutException as exc:
            raise TimeoutException(
                f"{description} | URL: {self.driver.current_url} | Page: {self.driver.title}"
            ) from exc

    def field(self, key, *, editable=False):
        condition = EC.element_to_be_clickable if editable else EC.visibility_of_element_located
        return self.until(condition(self.locator(key)), f"Cho truong {key}")

    def field_value(self, key, *, editable=False):
        return self.field(key, editable=editable).get_property("value")

    def enter_text(self, key, text):
        self.field(key, editable=True)
        self.type_text(*self.locator(key), text)

    def set_editor(self, textarea_id, text):
        """Wait for TinyMCE before writing and syncing the form value."""
        script = """
            const editor = window.tinymce
                && window.tinymce.get(arguments[0]);

            if (!editor || !editor.initialized
                || !editor.selection || !editor.getBody()) {
                return false;
            }

            editor.setContent(arguments[1]);
            editor.save();
            return true;
        """
        self.until(
            lambda driver: driver.execute_script(script, textarea_id, text),
            f"Cho TinyMCE {textarea_id} khoi tao xong",
        )

    def on_path(self, key):
        return urlsplit(self.driver.current_url).path.endswith(urlsplit(self.url(key)).path)

    def open(self, path):
        try:
            super().open(path)
        except NoAlertPresentException:
            # The browser may dismiss the previous form's prompt before Selenium handles it.
            super().open(path)

    def click(self, key, *, checked=None):
        wait = self.create_wait(CLICK_TIMEOUT)
        detail = "chua tim thay phan tu"

        def try_click(driver):
            nonlocal detail
            control = driver.find_element(*self.locator(key))
            if checked is not None and control.is_selected() == checked:
                return True
            if not control.is_enabled():
                detail = "phan tu dang bi vo hieu hoa"
                return False
            target, reason = driver.execute_script(CLICK_TARGET, control, checked is not None)
            if target is None:
                detail = reason
                return False
            try:
                target.click()
            except (ElementClickInterceptedException, ElementNotInteractableException) as exc:
                detail = (exc.msg or type(exc).__name__).splitlines()[0]
                return False
            return True

        try:
            wait.until(try_click)
        except TimeoutException as exc:
            raise TimeoutException(f"F004: khong bam duoc {key} ({detail})") from exc
        if checked is not None:
            wait.until(
                lambda driver: driver.find_element(*self.locator(key)).is_selected() == checked,
                f"F004: {key} chua doi sang checked={checked}",
            )

    def set_checkbox(self, key, value):
        if value:
            checked = value.strip().lower() in ("yes", "y", "1", "true", "x")
            self.click(key, checked=checked)

    def login_message(self):
        messages = []
        for element in self.driver.find_elements(*self.locator("login_errors")):
            message = " ".join(element.text.split()) if element.is_displayed() else ""
            if message and message not in messages:
                messages.append(message)
        if not messages and self.driver.title.lower().startswith(("error", "lỗi")):
            for element in self.driver.find_elements(*self.locator("main_region")):
                message = " ".join(element.text.split()) if element.is_displayed() else ""
                if message:
                    messages.append(message)
                    break
            if not messages:
                messages.append(self.driver.title)
        detail = " | ".join(messages)
        if self.PASSWORD:
            detail = detail.replace(str(self.PASSWORD), "[password]")
        return detail[:1200]

    def login(self, username, password):
        if not username or not password or password == "CHANGE_ME":
            raise RuntimeError("Dien TEACHER_USER va TEACHER_PASS trong config.py truoc khi chay F004.")
        self.driver.implicitly_wait(0)
        self.open(self.url("login_url"))
        self.until(
            lambda driver: driver.execute_script("return document.readyState") == "complete",
            "Cho trang dang nhap tai xong",
        )
        message = self.login_message()
        if message:
            raise RuntimeError(f"Moodle bao loi khi mo trang dang nhap: {message}")
        self.enter_text("login_username", username)
        self.enter_text("login_password", password)
        button = self.field("login_button", editable=True)
        self.click("login_button")

        def authenticated(driver):
            if not EC.staleness_of(button)(driver):
                return False
            if driver.execute_script("return document.readyState") != "complete":
                return False
            message = self.login_message()
            if message:
                raise RuntimeError(
                    f"Dang nhap Teacher that bai. Moodle: {message} | URL: {driver.current_url}"
                )
            return (
                not self.on_path("login_url")
                and driver.find_elements(*self.locator("logout"))
            )

        self.until(authenticated, "Cho Moodle xac nhan dang nhap Teacher va hien menu dang xuat")

    def course_section(self):
        def find_section(driver):
            query = parse_qs(urlsplit(driver.current_url).query)
            if not self.on_path("course_path") or query.get("id") != [self.course_id]:
                return False
            matches = driver.find_elements(*self.locator("course_section"))
            if len(matches) > 1:
                self.fail("Co nhieu section khop locator course_section.")
            return matches[0] if matches else False
        return self.until(find_section, "Cho section trong course da cau hinh")

    def course_quizzes(self):
        links = self.driver.find_elements(*self.locator("course_quiz_links"))
        names = self.locators["activity_name"]["value"]
        hidden = self.locators["hidden_activity_type"]["value"]
        records = self.driver.execute_script(QUIZ_LINKS_SCRIPT, links, names, hidden)
        quizzes = []
        for href, title in records:
            url = urlsplit(href)
            module = parse_qs(url.query).get("id")
            if url.path.endswith(self.url("quiz_path")) and module:
                quizzes.append((module[0], title))
        return quizzes

    def open_new_quiz(self, section_number):
        previous = self.driver.find_elements(*self.locator("quiz_name"))
        def new_name_field(driver):
            if not self.on_path("form_path") or (
                previous and not EC.staleness_of(previous[0])(driver)
            ):
                return False
            element = EC.element_to_be_clickable(self.locator("quiz_name"))(driver)
            return element and element.get_property("value") == ""
        for attempt in range(2):
            self.open(self.url("form_url", section_number=section_number))
            try:
                self.until(new_name_field, "Cho form tao quiz moi")
                return
            except TimeoutException:
                if attempt:
                    raise

    def expand_timing(self):
        year = self.locator("open_year")
        self.until(EC.presence_of_element_located(year), "Cho nhom Timing")
        if not self.driver.find_element(*year).is_displayed():
            self.click("timing_toggle")
        self.field("open_year")

    def select_value(self, key, value):
        element = self.field(key, editable=True)
        Select(element).select_by_value(str(value))

    def read_date(self, prefix):
        values = [
            int(self.field_value(f"{prefix}_{part}", editable=True))
            for part in DATE_PARTS
        ]
        return datetime(*values)

    def enter_date(self, prefix, value):
        if not value:
            return None
        self.set_checkbox(f"{prefix}_enabled", "no" if value == "off" else "yes")
        if value == "off":
            return None
        if value == "on_default":
            return self.read_date(prefix)
        date = datetime.strptime(value, DATE_FORMAT)
        for part in DATE_PARTS:
            self.select_value(f"{prefix}_{part}", getattr(date, part))
        return None

    def enter_duration(self, row, prefix):
        self.set_checkbox(f"{prefix}_enabled", row[f"{prefix}_enabled"])
        number = row[f"{prefix}_number"]
        if number != "":
            self.enter_text(f"{prefix}_number", number)
        if row[f"{prefix}_unit"]:
            self.select_value(f"{prefix}_unit", row[f"{prefix}_unit"])

    def enter_timing(self, row):
        self.expand_timing()
        captured = {
            "open": self.enter_date("open", row["open_quiz"]),
            "close": self.enter_date("close", row["close_quiz"]),
        }
        self.enter_duration(row, "limit")
        self.set_checkbox("limit_enabled", row["limit_enabled_after"])
        if row["expiry"]:
            self.select_value("expiry", row["expiry"])
        self.enter_duration(row, "grace")
        if row["expiry_after"]:
            self.select_value("expiry", row["expiry_after"])
            if row["expiry_after"] != "graceperiod":
                self.until(
                    EC.invisibility_of_element_located(self.locator("grace_number")),
                    "Cho an Submission grace period truoc khi luu",
                )
        return captured

    def verify_date(self, prefix, expected, captured):
        enabled = expected != "off"
        self.assertEqual(
            self.driver.find_element(*self.locator(f"{prefix}_enabled")).is_selected(),
            enabled,
            f"Enable cua {prefix}",
        )
        if enabled:
            date = captured[prefix] if expected == "captured" else datetime.strptime(expected, DATE_FORMAT)
            self.assertEqual(self.read_date(prefix), date, prefix)
        else:
            self.until(
                lambda driver: not driver.find_element(*self.locator(f"{prefix}_year")).is_enabled(),
                f"Cho tat cac o ngay gio cua {prefix}",
            )

    def verify_duration(self, row, prefix):
        self.assertEqual(
            self.field_value(f"{prefix}_number"),
            row[f"expected_{prefix}_number"],
            f"{prefix}: gia tri",
        )
        self.assertEqual(
            self.field_value(f"{prefix}_unit"),
            row[f"expected_{prefix}_unit"],
            f"{prefix}: don vi",
        )

    def verify_timing(self, row, captured):
        self.expand_timing()
        self.verify_date("open", row["expected_open"], captured)
        self.verify_date("close", row["expected_close"], captured)
        enabled = row["expected_limit_enabled"] == "yes"
        self.assertEqual(
            self.driver.find_element(*self.locator("limit_enabled")).is_selected(),
            enabled,
            "Enable cua Time limit",
        )
        if enabled:
            self.verify_duration(row, "limit")
        else:
            self.until(
                lambda driver: not driver.find_element(*self.locator("limit_number")).is_enabled(),
                "Cho tat o Time limit",
            )
        self.assertEqual(
            self.field_value("expiry"), row["expected_expiry"], "When time expires"
        )
        grace = self.locator("grace_number")
        if row["expected_grace_visible"] == "yes":
            self.until(EC.visibility_of_element_located(grace), "Cho hien Submission grace period")
            self.assertTrue(
                self.driver.find_element(*self.locator("grace_enabled")).is_selected(),
                "Enable cua Submission grace period",
            )
            self.verify_duration(row, "grace")
        else:
            self.until(EC.invisibility_of_element_located(grace), "Cho an Submission grace period")

    def open_settings(self, cmid):
        allowed_paths = self.row["settings_paths"].split("|")
        def settings_link(driver):
            for link in driver.find_elements(*self.locator("settings")):
                href = link.get_attribute("href")
                url = urlsplit(href)
                if url.path.endswith(tuple(allowed_paths)) and parse_qs(url.query).get("update") == [cmid]:
                    return href
            return False
        self.open(self.until(settings_link, f"Cho Settings cua cmid={cmid}"))
        self.until(
            lambda driver: self.on_path("form_path")
            and EC.visibility_of_element_located(self.locator("quiz_name"))(driver),
            "Cho form Settings cua quiz vua tao",
        )
        module = parse_qs(urlsplit(self.driver.current_url).query).get("update")
        if module:
            self.assertEqual(module, [cmid], "Settings cua sai quiz")
        else:
            hidden = self.driver.find_element(*self.locator("course_module"))
            self.assertEqual(hidden.get_property("value"), cmid, "Settings cua sai quiz")

    def verify_field_error(self, row):
        expected_at = row["expected_at"]
        def validation_message(driver):
            if any(self.on_path(key) for key in ("quiz_path", "course_path", "section_path")):
                self.fail(f"Moodle da luu khi phai bao loi o {expected_at}: {driver.current_url}")
            for element in driver.find_elements(*self.locator(expected_at)):
                if element.is_displayed() and element.text.strip():
                    return element.text.strip()
            return False
        message = self.until(validation_message, f"Cho loi tai {expected_at}")
        self.assertTrue(self.on_path("expected_path"), self.driver.current_url)
        if row["expected_result"] != "{NONEMPTY}":
            self.assertIn(parse_value(row["expected_result"]), message, expected_at)

    def verify_submission(self, row, quiz_name, captured, before_ids):
        if row["expected_at"].startswith("error_"):
            self.verify_field_error(row)
            return
        expected = (
            quiz_name if row["expected_result"] == row["quiz_name"]
            else parse_value(row["expected_result"])
        )
        if row["expected_at"] == "course_quiz_links":
            def returned_to_course(driver):
                if self.on_path("course_path"):
                    return parse_qs(urlsplit(driver.current_url).query).get("id") == [self.course_id]
                if self.on_path("section_path"):
                    return driver.find_elements(*self.locator("course_marker"))
                return False
            self.until(returned_to_course, "Cho trang course hoac section dung khoa hoc")
            self.open(self.course_url)
            self.course_section()
            self.until(
                lambda driver: any(
                    module not in before_ids and title == expected
                    for module, title in self.course_quizzes()
                ),
                "Cho link quiz moi trong section",
            )
            return
        self.until(lambda driver: self.on_path("expected_path"), "Cho trang quiz sau khi luu")
        self.assertEqual(row["expected_at"], "quiz_heading")
        cmid = parse_qs(urlsplit(self.driver.current_url).query).get("id", [""])[0]
        self.assertTrue(cmid.isdigit(), "Thieu course-module id trong URL")
        self.until(
            lambda driver: any(
                heading.is_displayed() and heading.get_property("textContent").strip() == expected
                for heading in driver.find_elements(*self.locator(row["expected_at"]))
            ),
            f"Cho tieu de quiz khop du {len(expected)} ky tu",
        )
        if captured is not None:
            self.open_settings(cmid)
            self.assertEqual(self.field_value("quiz_name"), quiz_name)
            if row["display_description"]:
                self.assertEqual(
                    self.driver.find_element(*self.locator("display_description")).is_selected(),
                    row["display_description"] == "yes",
                )
            self.verify_timing(row, captured)

    def test_create_quiz_level2(self):
        for row in self.rows:
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"], flush=True)
                self.use_row(row)
                self.open(self.course_url)
                section = self.course_section()
                section_number = (
                    section.get_dom_attribute("data-number")
                    or (section.get_dom_attribute("id") or "").removeprefix("section-")
                )
                self.assertTrue(section_number.isdigit(), "Khong doc duoc so thu tu section")
                before_ids = (
                    {module for module, _ in self.course_quizzes()}
                    if row["expected_at"] == "course_quiz_links" else set()
                )
                self.open_new_quiz(section_number)
                quiz_name = "" if row["quiz_name"] == "{EMPTY}" else parse_value(row["quiz_name"])
                self.enter_text("quiz_name", quiz_name)
                if row.get("description"):
                    description_id = self.locators["description"]["value"]
                    description = (
                        "" if row["description"] == "{EMPTY}" else parse_value(row["description"])
                    )
                    self.set_editor(description_id, description)
                self.set_checkbox("display_description", row.get("display_description", ""))
                has_timing = any(row.get(key) for key in ("open_quiz", "close_quiz", "limit_enabled", "expiry"))
                captured = self.enter_timing(row) if has_timing else None
                self.click(row["click"])
                self.verify_submission(row, quiz_name, captured, before_ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
