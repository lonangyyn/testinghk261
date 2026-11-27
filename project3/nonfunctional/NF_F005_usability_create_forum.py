"""F005 non-functional test: responsive Create Forum form.

Requirement: at mobile (375x812), tablet (768x1024), and laptop (1366x768)
viewport sizes, the form has no horizontal page overflow; Forum name and
Save and return to course are visible, enabled, and usable. A Forum must be
created successfully at each size. Chrome DevTools fixes the actual viewport
size because headless Chrome clamps small set_window_size requests.

Set F005_TEACHER_PASS and, if needed, F005_COURSE_ID before running. The
shared config values remain available as fallbacks for local setups.
"""

import os
import sys
import unittest
from uuid import uuid4

from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402


SCREENS = ((375, 812), (768, 1024), (1366, 768))


class NFCreateForumResponsive(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = os.environ.get("F005_TEACHER_PASS", config.TEACHER_PASS)

    def setUp(self):
        self.driver = create_driver()
        try:
            for _ in range(3):
                try:
                    self.login(self.USERNAME, self.PASSWORD)
                    if "/login/" not in self.driver.current_url:
                        return
                except (NoSuchElementException, StaleElementReferenceException):
                    if (self.driver.current_url.startswith(config.BASE_URL)
                            and "/login/" not in self.driver.current_url):
                        return
                    continue
            self.fail("Moodle teacher login failed after three attempts: %s" %
                      self.driver.current_url)
        except Exception:
            self.driver.quit()
            raise

    def _assert_control_usable(self, element, label):
        self.assertTrue(element.is_displayed(), "%s is hidden" % label)
        self.assertTrue(element.is_enabled(), "%s is disabled" % label)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({behavior:'instant',block:'center',inline:'center'});",
            element,
        )
        bounds = self.driver.execute_script(
            "const r=arguments[0].getBoundingClientRect();"
            "return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,"
            "width:window.innerWidth,height:window.innerHeight};",
            element,
        )
        self.assertGreaterEqual(bounds["left"], -1, "%s is clipped on the left" % label)
        self.assertLessEqual(bounds["right"], bounds["width"] + 1,
                             "%s is clipped on the right" % label)
        self.assertGreaterEqual(bounds["top"], -1, "%s is above the viewport" % label)
        self.assertLessEqual(bounds["bottom"], bounds["height"] + 1,
                             "%s is below the viewport" % label)

    def test_forum_form_on_screen_sizes(self):
        course_id = os.environ.get("F005_COURSE_ID", str(config.COURSE_ID_FORUM))
        run_id = uuid4().hex[:8]
        for width, height in SCREENS:
            with self.subTest(size="%dx%d" % (width, height)):
                try:
                    self.driver.set_window_size(width, height)
                    self.driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
                        "width": width, "height": height,
                        "deviceScaleFactor": 1, "mobile": False,
                    })
                    self.open_add_activity_form("forum", course_id)
                    name = WebDriverWait(self.driver, 20).until(
                        EC.presence_of_element_located((By.ID, "id_name"))
                    )
                    self.assertNotIn("/login/", self.driver.current_url)
                    self.assertIn("/course/modedit.php", self.driver.current_url)

                    layout = self.driver.execute_script(
                        "return {window:window.innerWidth,"
                        "viewport:document.documentElement.clientWidth,"
                        "content:Math.max(document.documentElement.scrollWidth,"
                        "document.body.scrollWidth)};"
                    )
                    self.assertEqual(width, layout["window"], "Wrong browser viewport width")
                    self.assertLessEqual(layout["content"], layout["viewport"] + 1,
                                         "Create Forum form has horizontal overflow")

                    self._assert_control_usable(name, "Forum name")
                    forum_name = "NF_F005_%dx%d_%s" % (width, height, run_id)
                    name.clear()
                    name.send_keys(forum_name)

                    save = self.driver.find_element(By.ID, "id_submitbutton2")
                    self._assert_control_usable(save, "Save and return to course")
                    self.screenshot("NF_F005_%dx%d_form" % (width, height))
                    save.click()

                    WebDriverWait(self.driver, 20).until(
                        lambda driver: "/course/modedit.php" not in driver.current_url
                    )
                    WebDriverWait(self.driver, 20).until(
                        lambda driver: forum_name in driver.find_element(By.TAG_NAME, "body").text
                    )
                    print("PASS NF_F005 %dx%d: viewport=%d, client=%d, content=%d, forum=%s" % (
                        width, height, layout["window"], layout["viewport"],
                        layout["content"], forum_name
                    ), flush=True)
                except Exception:
                    self.screenshot("NF_F005_%dx%d_failure" % (width, height))
                    raise


if __name__ == "__main__":
    unittest.main(verbosity=2)
