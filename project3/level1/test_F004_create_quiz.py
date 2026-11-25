"""F004 - Create Quiz  |  Tester: Le Hoang Thao Nhi
Level 1: data-driven - data/F004_create_quiz.csv
Chay:  python level1/test_F004_create_quiz.py
"""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, parse_value, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F004_create_quiz.csv")

BUTTONS = {
    "save_return": "id_submitbutton2",
    "save_display": "id_submitbutton",
    "cancel": "id_cancel",
}


class TestCreateQuiz(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def test_create_quiz(self):
        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                # Step 1-2: mo form New Quiz
                # TODO (Nhi): doi section neu quiz phai nam trong section "Quiz Test"
                self.open_add_activity_form("quiz", config.COURSE_ID_SHARED, section=0)

                # Step 3-4: Name, Description, Display description
                self.type_text(By.ID, "id_name", parse_value(row["quiz_name"]))
                if row.get("description"):
                    self.set_editor("id_introeditor", parse_value(row["description"]))
                self.set_checkbox(By.ID, "id_showdescription", row.get("display_description", ""))

                # TODO (Nhi): phan Timing, vd:
                #   self.set_date("timeopen", row["open_quiz"])
                #   self.set_date("timeclose", row["close_quiz"])
                #   time limit: id_timelimit_enabled, id_timelimit_number, id_timelimit_timeunit

                # Step 5
                self.click(By.ID, BUTTONS[row["button"]])
                self.verify_expected(row["expected_result"], row["tc_id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
