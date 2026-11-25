"""F001 - Create Course  |  Tester: Doan Thi Huong Lan
Level 2: data-driven + URL va element (locator) cung lay tu file
  - data/F001_create_course_data.csv
  - data/F001_create_course_locators.csv
Chay:  python level2/test_F001_create_course.py
"""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, read_data, read_locators  # noqa: E402
from common.level2_runner import run_row  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F001_create_course_data.csv")
LOCATOR_FILE = data_path(__file__, "data", "F001_create_course_locators.csv")


class TestCreateCourseLevel2(MoodleBaseTest):
    USERNAME = config.ADMIN_USER
    PASSWORD = config.ADMIN_PASS

    def test_create_course_level2(self):
        locators = read_locators(LOCATOR_FILE)
        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                run_row(self, row, locators)


if __name__ == "__main__":
    unittest.main(verbosity=2)
