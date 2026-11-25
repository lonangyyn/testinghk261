"""NF - F004 Create Quiz  |  Tester: Le Hoang Thao Nhi
Loai NFR (goi y): COMPATIBILITY - chay duoc tren nhieu trinh duyet
Yeu cau: tao Quiz hop le thanh cong tren Chrome, Edge, Firefox
Cong cu: Selenium WebDriver (nhieu driver)
"""
import os
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402,F401

import config  # noqa: E402,F401
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402,F401

BROWSERS = ["chrome", "edge", "firefox"]   # bo trinh duyet nao may khong cai


class NFCreateQuizCompatibility(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def setUp(self):
        pass   # tu tao driver trong test cho tung trinh duyet

    def tearDown(self):
        pass

    @unittest.skip("TODO (Nhi): xoa dong nay khi lam xong")
    def test_create_quiz_on_browsers(self):
        for browser in BROWSERS:
            with self.subTest(browser=browser):
                self.driver = create_driver(browser)
                try:
                    self.login(self.USERNAME, self.PASSWORD)
                    # TODO: mo form quiz, nhap ten "NF_Quiz_<browser>", Save and display
                    #       verify ten quiz hien thi tren trang
                    pass
                finally:
                    self.driver.quit()


if __name__ == "__main__":
    unittest.main(verbosity=2)
