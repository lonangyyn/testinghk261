"""NF - F005 Create Forum  |  Tester: Nguyen Song Minh Luan
Loai NFR (goi y): USABILITY / RESPONSIVE
Yeu cau: o man hinh dien thoai (375x812) form tao Forum van hien thi day du:
         khong bi cuon ngang, o Forum name va nut Save nhin thay va bam duoc
Cong cu: Selenium (set_window_size)
"""
import os
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402,F401

import config  # noqa: E402,F401
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402,F401

SCREENS = [(375, 812), (768, 1024), (1366, 768)]   # mobile, tablet, laptop


class NFCreateForumResponsive(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    @unittest.skip("TODO (Luan): xoa dong nay khi lam xong")
    def test_forum_form_on_screen_sizes(self):
        for w, h in SCREENS:
            with self.subTest(size="%dx%d" % (w, h)):
                self.driver.set_window_size(w, h)
                self.open_add_activity_form("forum", config.COURSE_ID_FORUM)
                # khong co thanh cuon ngang
                scroll_w = self.driver.execute_script("return document.documentElement.scrollWidth")
                client_w = self.driver.execute_script("return document.documentElement.clientWidth")
                self.assertLessEqual(scroll_w, client_w)
                # TODO: kiem tra id_name va id_submitbutton2 is_displayed(); thu tao forum thanh cong
                self.screenshot("forum_%dx%d" % (w, h))


if __name__ == "__main__":
    unittest.main(verbosity=2)
