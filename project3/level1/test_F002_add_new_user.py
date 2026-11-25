"""F002 - Add New User  |  Tester: Bui Thi Ngoc Huyen
Level 1: data-driven - data/F002_add_new_user.csv
Chay:  python level1/test_F002_add_new_user.py

Luu y: username + email phai chua ton tai -> dung {RAND} trong file data.
"""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402

from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, parse_value, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F002_add_new_user.csv")

BUTTONS = {
    "create": "id_submitbutton",
    "cancel": "id_cancel",
}


class TestAddNewUser(MoodleBaseTest):
    # dung tai khoan admin

    def test_add_new_user(self):
        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                # Site administration -> Users -> Add a new user
                self.open("/user/editadvanced.php?id=-1")

                self.type_text(By.ID, "id_username", parse_value(row["username"]))
                self.type_password(By.ID, "id_newpassword", parse_value(row["new_password"]))
                self.type_text(By.ID, "id_firstname", parse_value(row["first_name"]))
                self.type_text(By.ID, "id_lastname", parse_value(row["last_name"]))
                self.type_text(By.ID, "id_email", parse_value(row["email"]))

                # TODO (Huyen): them cot cho cac test case con lai, vd:
                #   create password -> self.set_checkbox(By.ID, "id_createpassword", row["create_password"])
                #   suspended       -> self.set_checkbox(By.ID, "id_suspended", row["suspended"])
                #   phone1/phone2, institution, department ... -> id_phone1, id_institution, ...

                self.click(By.ID, BUTTONS[row["button"]])
                self.verify_expected(row["expected_result"], row["tc_id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
