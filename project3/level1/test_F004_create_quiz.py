"""F004 - Create Quiz  |  Tester: Le Hoang Thao Nhi
Level 1: data-driven - data/F004_create_quiz.csv
Chay:  python level1/test_F004_create_quiz.py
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
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, parse_value, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F004_create_quiz.csv")
WAIT_TIMEOUT = 20
CLICK_TIMEOUT = 10
POLL_INTERVAL = 0.25
DATE_PARTS = ("year", "month", "day", "hour", "minute")
DATE_FORMAT = "%d/%m/%Y %H:%M"
FORM_PATH = "/course/modedit.php"
COURSE_PATH = "/course/view.php"
SECTION_PATH = "/course/section.php"
QUIZ_PATH = "/mod/quiz/view.php"
SECTION = (
    By.XPATH,
    "//*[@data-for='section' or (starts-with(@id,'section-') and number(substring-after(@id,'section-')) >= 0)]"
    "[@aria-label='Quiz Test' or @data-sectionname='Quiz Test' or "
    ".//button[@data-action='open-addingcontent' and @aria-label=\"Insert content in section 'Quiz Test'\"] or "
    ".//*[self::h2 or self::h3 or self::h4]"
    "[normalize-space(.)='Quiz Test' or .//*[normalize-space(text())='Quiz Test']]]",
)
TIMING_TOGGLE = (
    "#id_timing [data-bs-toggle='collapse'], #id_timing [data-toggle='collapse'], "
    "[aria-controls='id_timingcontainer'], #id_timing legend a, #id_timing .ftoggler a"
)

BUTTONS = {
    "save_return": "id_submitbutton2",
    "save_display": "id_submitbutton",
    "cancel": "id_cancel",
}

# A styled checkbox may receive clicks through its label.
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
return Array.from(arguments[0].querySelectorAll('a[href*="/mod/quiz/view.php"]'), link => {
    const name = (link.querySelector('.instancename') || link).cloneNode(true);
    name.querySelectorAll('.accesshide,.visually-hidden,.sr-only,[aria-hidden="true"]')
        .forEach(el => el.remove());
    return [link.href, name.textContent.trim()];
});
"""


class TestCreateQuiz(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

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

    def field(self, field_id, *, editable=False):
        condition = EC.element_to_be_clickable if editable else EC.visibility_of_element_located
        return self.until(condition((By.ID, field_id)), f"Cho truong {field_id}")

    def field_value(self, field_id, *, editable=False):
        return self.field(field_id, editable=editable).get_property("value")

    def enter_text(self, field_id, text):
        self.field(field_id, editable=True)
        self.type_text(By.ID, field_id, text)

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

    def on_path(self, path):
        return urlsplit(self.driver.current_url).path.endswith(path)

    def open(self, path):
        try:
            super().open(path)
        except NoAlertPresentException:
            # The browser may dismiss the previous form's prompt before Selenium handles it.
            super().open(path)

    def click(self, by, locator, *, checked=None):
        wait = self.create_wait(CLICK_TIMEOUT)
        detail = "chua tim thay phan tu"

        def try_click(driver):
            nonlocal detail
            control = driver.find_element(by, locator)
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
            raise TimeoutException(f"F004: khong bam duoc {locator} ({detail})") from exc
        if checked is not None:
            wait.until(
                lambda driver: driver.find_element(by, locator).is_selected() == checked,
                f"F004: {locator} chua doi sang checked={checked}",
            )

    def set_checkbox(self, by, locator, value):
        if value:
            checked = value.strip().lower() in ("yes", "y", "1", "true", "x")
            self.click(by, locator, checked=checked)

    def login_message(self):
        selectors = (
            "#loginerrormessage, .loginerrors, .alert-danger, .errorbox, "
            "[data-rel='fatalerror']"
        )
        messages = []
        for element in self.driver.find_elements(By.CSS_SELECTOR, selectors):
            message = " ".join(element.text.split()) if element.is_displayed() else ""
            if message and message not in messages:
                messages.append(message)
        if not messages and self.driver.title.lower().startswith(("error", "lỗi")):
            error_regions = self.driver.find_elements(
                By.CSS_SELECTOR, "#region-main, main, .login-container"
            )
            for element in error_regions:
                message = " ".join(element.text.split()) if element.is_displayed() else ""
                if message:
                    messages.append(message)
                    break
            if not messages:
                messages.append(self.driver.title)
        # Redact the configured password before reporting Moodle's error.
        detail = " | ".join(messages)
        if self.PASSWORD:
            detail = detail.replace(str(self.PASSWORD), "[password]")
        return detail[:1200]

    def login(self, username, password):
        if not username or not password or password == "CHANGE_ME":
            raise RuntimeError("Dien TEACHER_USER va TEACHER_PASS trong config.py truoc khi chay F004.")
        self.driver.implicitly_wait(0)
        self.open("/login/index.php")
        self.until(
            lambda driver: driver.execute_script("return document.readyState") == "complete",
            "Cho trang dang nhap tai xong",
        )
        message = self.login_message()
        if message:
            raise RuntimeError(f"Moodle bao loi khi mo trang dang nhap: {message}")
        self.enter_text("username", username)
        self.enter_text("password", password)
        button = self.field("loginbtn", editable=True)
        self.click(By.ID, "loginbtn")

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
                not self.on_path("/login/index.php")
                and driver.find_elements(By.CSS_SELECTOR, 'a[href*="/login/logout.php"]')
            )

        self.until(authenticated, "Cho Moodle xac nhan dang nhap Teacher va hien menu dang xuat")

    def course_section(self):
        def find_section(driver):
            query = parse_qs(urlsplit(driver.current_url).query)
            if not self.on_path(COURSE_PATH) or query.get("id") != [str(config.COURSE_ID_SHARED)]:
                return False
            matches = driver.find_elements(*SECTION)
            if len(matches) > 1:
                self.fail("Co nhieu section cung ten Quiz Test trong course.")
            return matches[0] if matches else False

        return self.until(find_section, "Cho section Quiz Test trong course da cau hinh")

    def course_quizzes(self):
        # Read the activity name without its screen-reader-only module type.
        section = self.driver.find_element(*SECTION)
        links = self.driver.execute_script(QUIZ_LINKS_SCRIPT, section)
        quizzes = []
        for href, title in links:
            url = urlsplit(href)
            module = parse_qs(url.query).get("id")
            if url.path.endswith(QUIZ_PATH) and module:
                quizzes.append((module[0], title))
        return quizzes

    def open_new_quiz(self, section_number):
        previous = self.driver.find_elements(By.ID, "id_name")

        def new_name_field(driver):
            if not self.on_path(FORM_PATH) or (
                previous and not EC.staleness_of(previous[0])(driver)
            ):
                return False
            element = EC.element_to_be_clickable((By.ID, "id_name"))(driver)
            return element and element.get_property("value") == ""

        # Only the GET for a fresh form can be retried. Submit is a separate action.
        for attempt in range(2):
            self.open(
                f"{FORM_PATH}?add=quiz&course={config.COURSE_ID_SHARED}"
                f"&section={section_number}&return=0"
            )
            try:
                self.until(new_name_field, "Cho form New Quiz moi va o Name san sang")
                return
            except TimeoutException:
                if attempt:
                    raise

    def expand_timing(self):
        year = (By.ID, "id_timeopen_year")
        self.until(EC.presence_of_element_located(year), "Cho nhom Timing")
        if not self.driver.find_element(*year).is_displayed():
            self.click(By.CSS_SELECTOR, TIMING_TOGGLE)
        self.field("id_timeopen_year")

    def select_value(self, field_id, value):
        element = self.field(field_id, editable=True)
        Select(element).select_by_value(str(value))

    def read_date(self, prefix):
        values = [
            int(self.field_value(f"id_{prefix}_{part}", editable=True))
            for part in DATE_PARTS
        ]
        return datetime(*values)

    def enter_date(self, prefix, value):
        if not value:
            return None
        self.set_checkbox(By.ID, f"id_{prefix}_enabled", "no" if value == "off" else "yes")
        if value == "off":
            return None
        if value == "on_default":
            return self.read_date(prefix)
        date = datetime.strptime(value, DATE_FORMAT)
        for part in DATE_PARTS:
            self.select_value(f"id_{prefix}_{part}", getattr(date, part))
        return None

    def enter_duration(self, row, key, prefix):
        self.set_checkbox(By.ID, f"id_{prefix}_enabled", row[f"{key}_enabled"])
        number = row[f"{key}_number"]
        if number != "":
            self.enter_text(f"id_{prefix}_number", number)
        if row[f"{key}_unit"]:
            self.select_value(f"id_{prefix}_timeunit", row[f"{key}_unit"])

    def enter_timing(self, row):
        self.expand_timing()
        captured = {
            "timeopen": self.enter_date("timeopen", row["open_quiz"]),
            "timeclose": self.enter_date("timeclose", row["close_quiz"]),
        }
        self.enter_duration(row, "limit", "timelimit")
        self.set_checkbox(By.ID, "id_timelimit_enabled", row["limit_enabled_after"])
        if row["expiry"]:
            self.select_value("id_overduehandling", row["expiry"])
        self.enter_duration(row, "grace", "graceperiod")
        if row["expiry_after"]:
            self.select_value("id_overduehandling", row["expiry_after"])
            if row["expiry_after"] != "graceperiod":
                self.until(
                    EC.invisibility_of_element_located((By.ID, "id_graceperiod_number")),
                    "Cho an Submission grace period truoc khi luu",
                )
        return captured

    def verify_date(self, prefix, expected, captured):
        enabled = expected != "off"
        self.assertEqual(
            self.driver.find_element(By.ID, f"id_{prefix}_enabled").is_selected(),
            enabled,
            f"Enable cua {prefix}",
        )
        if enabled:
            date = captured[prefix] if expected == "captured" else datetime.strptime(expected, DATE_FORMAT)
            self.assertEqual(self.read_date(prefix), date, prefix)
        else:
            self.until(
                lambda driver: not driver.find_element(By.ID, f"id_{prefix}_year").is_enabled(),
                f"Cho tat cac o ngay gio cua {prefix}",
            )

    def verify_duration(self, row, key, prefix):
        self.assertEqual(
            self.field_value(f"id_{prefix}_number"),
            row[f"expected_{key}_number"],
            f"{prefix}: gia tri",
        )
        self.assertEqual(
            self.field_value(f"id_{prefix}_timeunit"),
            row[f"expected_{key}_unit"],
            f"{prefix}: don vi",
        )

    def verify_timing(self, row, captured):
        self.expand_timing()
        self.verify_date("timeopen", row["expected_open"], captured)
        self.verify_date("timeclose", row["expected_close"], captured)
        enabled = row["expected_limit_enabled"] == "yes"
        self.assertEqual(
            self.driver.find_element(By.ID, "id_timelimit_enabled").is_selected(),
            enabled,
            "Enable cua Time limit",
        )
        if enabled:
            self.verify_duration(row, "limit", "timelimit")
        else:
            self.until(
                lambda driver: not driver.find_element(By.ID, "id_timelimit_number").is_enabled(),
                "Cho tat o Time limit",
            )
        self.assertEqual(
            self.field_value("id_overduehandling"), row["expected_expiry"], "When time expires"
        )
        grace = (By.ID, "id_graceperiod_number")
        if row["expected_grace_visible"] == "yes":
            self.until(EC.visibility_of_element_located(grace), "Cho hien Submission grace period")
            self.assertTrue(
                self.driver.find_element(By.ID, "id_graceperiod_enabled").is_selected(),
                "Enable cua Submission grace period",
            )
            self.verify_duration(row, "grace", "graceperiod")
        else:
            self.until(EC.invisibility_of_element_located(grace), "Cho an Submission grace period")

    def open_settings(self, cmid):
        def settings_link(driver):
            for link in driver.find_elements(By.CSS_SELECTOR, 'a[href*="update="]'):
                href = link.get_attribute("href")
                url = urlsplit(href)
                if (
                    url.path.endswith((FORM_PATH, "/course/mod.php"))
                    and parse_qs(url.query).get("update") == [cmid]
                ):
                    return href
            return False

        # Follow the settings URL emitted by Moodle for this newly saved quiz.
        self.open(self.until(settings_link, f"Cho lien ket Settings cua cmid={cmid}"))
        self.until(
            lambda driver: self.on_path(FORM_PATH)
            and EC.visibility_of_element_located((By.ID, "id_name"))(driver),
            "Cho form Settings cua quiz vua tao",
        )
        module = parse_qs(urlsplit(self.driver.current_url).query).get("update")
        if module:
            self.assertEqual(module, [cmid], "Settings cua sai quiz")
        else:
            hidden = self.driver.find_element(By.CSS_SELECTOR, 'input[name="coursemodule"]')
            self.assertEqual(hidden.get_property("value"), cmid, "Settings cua sai quiz")

    def verify_field_error(self, row):
        field = row["expected_at"].removeprefix("error_")
        selector = (
            f"#id_error_{field}, #id_error_{field}_number, "
            f"#fitem_id_{field} .invalid-feedback, #fgroup_id_{field} .invalid-feedback, "
            f"#fitem_id_{field} .form-control-feedback, "
            f"#fgroup_id_{field} .form-control-feedback"
        )

        def validation_message(driver):
            if self.on_path(QUIZ_PATH) or self.on_path(COURSE_PATH):
                self.fail(f"Moodle da luu va chuyen trang khi phai bao loi o {field}: {driver.current_url}")
            for element in driver.find_elements(By.CSS_SELECTOR, selector):
                if element.is_displayed() and element.text.strip():
                    return element.text.strip()
            return False

        message = self.until(validation_message, f"Cho noi dung loi tai {field}")
        self.assertTrue(self.on_path(row["expected_path"]), self.driver.current_url)
        if row["expected_result"] != "{NONEMPTY}":
            self.assertIn(parse_value(row["expected_result"]), message, f"Loi tai {field}")

    def verify_submission(self, row, quiz_name, captured, before_ids):
        if row["expected_at"].startswith("error_"):
            self.verify_field_error(row)
            return

        expected = (
            quiz_name
            if row["expected_result"] == row["quiz_name"]
            else parse_value(row["expected_result"])
        )
        if row["expected_at"] == "course_quiz_links":
            def returned_to_course(driver):
                if self.on_path(COURSE_PATH):
                    query = parse_qs(urlsplit(driver.current_url).query)
                    return query.get("id") == [str(config.COURSE_ID_SHARED)]
                if self.on_path(SECTION_PATH):
                    body = driver.find_element(By.TAG_NAME, "body")
                    classes = body.get_dom_attribute("class") or ""
                    return f"course-{config.COURSE_ID_SHARED}" in classes.split()
                return False

            self.until(returned_to_course, "Cho trang course hoac section thuoc dung khoa hoc sau khi luu")
            # Inspect Quiz Test in the complete course, regardless of the return-page format.
            self.open(f"{COURSE_PATH}?id={config.COURSE_ID_SHARED}")
            self.course_section()
            self.until(
                lambda driver: any(
                    module not in before_ids and title == expected
                    for module, title in self.course_quizzes()
                ),
                f"Cho link quiz moi mang ten {expected} trong Quiz Test",
            )
            return

        self.until(
            lambda driver: self.on_path(row["expected_path"]),
            f"Cho {row['expected_path']} sau khi luu",
        )
        self.assertEqual(row["expected_at"], "quiz_heading")
        params = parse_qs(urlsplit(self.driver.current_url).query)
        cmid = params.get("id", [""])[0]
        self.assertTrue(cmid.isdigit(), f"Thieu course-module id trong URL: {self.driver.current_url}")
        headings = (By.CSS_SELECTOR, "#page-header h1, #region-main h1, main h1")
        self.until(
            lambda driver: any(
                heading.is_displayed()
                and heading.get_property("textContent").strip() == expected
                for heading in driver.find_elements(*headings)
            ),
            f"Cho tieu de quiz khop du {len(expected)} ky tu",
        )
        if captured is not None:
            self.open_settings(cmid)
            self.assertEqual(self.field_value("id_name"), quiz_name)
            if row["display_description"]:
                self.assertEqual(
                    self.driver.find_element(By.ID, "id_showdescription").is_selected(),
                    row["display_description"] == "yes",
                )
            self.verify_timing(row, captured)

    def test_create_quiz(self):
        self.driver.implicitly_wait(0)
        course_url = f"{COURSE_PATH}?id={config.COURSE_ID_SHARED}"
        self.open(course_url)
        section = self.course_section()
        section_number = (
            section.get_dom_attribute("data-number")
            or (section.get_dom_attribute("id") or "").removeprefix("section-")
        )
        self.assertTrue(section_number.isdigit(), "Khong doc duoc so thu tu cua section Quiz Test")

        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"], flush=True)
                before_ids = set()
                if row["expected_at"] == "course_quiz_links":
                    self.open(course_url)
                    self.course_section()
                    before_ids = {module for module, _ in self.course_quizzes()}
                self.open_new_quiz(section_number)
                quiz_name = parse_value(row["quiz_name"])
                self.enter_text("id_name", quiz_name)
                if row.get("description"):
                    self.set_editor("id_introeditor", parse_value(row["description"]))
                self.set_checkbox(By.ID, "id_showdescription", row.get("display_description", ""))
                has_timing = any(
                    row.get(column)
                    for column in ("open_quiz", "close_quiz", "limit_enabled", "expiry")
                )
                captured = self.enter_timing(row) if has_timing else None
                self.click(By.ID, BUTTONS[row["button"]])
                self.verify_submission(row, quiz_name, captured, before_ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
