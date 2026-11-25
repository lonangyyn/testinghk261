"""NF - F002 Add New User  |  Tester: Bui Thi Ngoc Huyen
Loai NFR (goi y): SECURITY
Yeu cau 1: o New password phai bi che (input type="password") khi nhap
Yeu cau 2: nhap <script> vao First name -> khong bi thuc thi (khong bat alert), hien thi dang text
Cong cu: Selenium
"""
import os
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402,F401

import config  # noqa: E402,F401
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402,F401

XSS_TEXT = "<script>alert('xss')</script>"


class NFAddUserSecurity(MoodleBaseTest):

    @unittest.skip("TODO (Huyen): xoa dong nay khi lam xong")
    def test_password_is_masked(self):
        self.open("/user/editadvanced.php?id=-1")
        self.type_password(By.ID, "id_newpassword", "Test@12345")
        field = self.driver.find_element(By.ID, "id_newpassword")
        self.assertEqual(field.get_attribute("type"), "password")

    @unittest.skip("TODO (Huyen)")
    def test_xss_in_first_name(self):
        # 1. tao user voi first name = XSS_TEXT (username/email dung time.time() cho khoi trung)
        # 2. mo trang profile / danh sach user
        # 3. kiem tra KHONG co alert: dung try self.driver.switch_to.alert -> neu co thi fail
        # 4. kiem tra text XSS_TEXT hien thi nguyen van tren trang (da duoc escape)
        pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
