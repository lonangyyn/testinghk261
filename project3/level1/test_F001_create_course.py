"""F001 - Create Course  |  Tester: Doan Thi Huong Lan
Level 1: data-driven - data/F001_create_course.csv
Chay:  python level1/test_F001_create_course.py

Luu y: short name phai la duy nhat -> dung {RAND} trong file data de moi lan chay khong bi trung.
"""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402

from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, parse_value, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F001_create_course.csv")

BUTTONS = {
    "save_display": "id_saveanddisplay",
    "save_return": "id_saveandreturn",
    "cancel": "id_cancel",
}


class TestCreateCourse(MoodleBaseTest):
    # dung tai khoan admin (mac dinh cua MoodleBaseTest)

    def test_create_course(self):
        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                # Mo form Add a new course
                self.open("/course/edit.php?category=1")

                self.type_text(By.ID, "id_fullname", parse_value(row["full_name"]))
                self.type_text(By.ID, "id_shortname", parse_value(row["short_name"]))
                self.type_text(By.ID, "id_idnumber", parse_value(row.get("id_number", "")))
                self.set_date("startdate", row.get("start_date", ""))
                self.set_date("enddate", row.get("end_date", ""))  # "off" = tat Course end date

                # TODO (Lan): them cot cho cac test case con lai, vd:
                #   visibility     -> self.select_by_text(By.ID, "id_visible", row["visibility"])  # Show / Hide
                #   course format  -> self.select_by_text(By.ID, "id_format", row["format"])
                #   number of sections / announcements ...

                self.click(By.ID, BUTTONS[row["button"]])
                self.verify_expected(row["expected_result"], row["tc_id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
