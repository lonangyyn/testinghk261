"""F003 - Create Assignment  |  Tester: Nguyen Thi Kim Loan
Level 1: data-driven - du lieu + expected result nam trong data/F003_create_assignment.csv
Chay:  python level1/test_F003_create_assignment.py
"""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, parse_value, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F003_create_assignment.csv")

BUTTONS = {
    "save_return": "id_submitbutton2",
    "save_display": "id_submitbutton",
    "cancel": "id_cancel",
}


class TestCreateAssignment(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def test_create_assignment(self):
        rows = read_data(DATA_FILE)
        for row in rows:
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                # Step 1-2: bat edit mode + Add activity -> Assignment (vao thang form)
                self.open_add_activity_form("assign", config.COURSE_ID_SHARED)

                # Step 3: nhap du lieu tu file data
                self.type_text(By.ID, "id_name", parse_value(row["assignment_name"]))
                if row.get("description"):
                    self.set_editor("id_introeditor", parse_value(row["description"]))
                self.set_date("allowsubmissionsfromdate", row.get("allow_submissions_from", ""))
                self.set_date("duedate", row.get("due_date", ""))
                self.set_date("cutoffdate", row.get("cut_off_date", ""))

                # TODO (Loan): them cac cot khac neu can, vd:
                #   submission types  -> self.set_checkbox(By.ID, "id_assignsubmission_file_enabled", row["file_submission"])
                #   max grade         -> self.type_text(By.ID, "id_grade_modgrade_point", row["max_grade"])
                #   grading due date  -> self.set_date("gradingduedate", row["grading_due_date"])

                # Step 4: bam nut
                self.click(By.ID, BUTTONS[row["button"]])

                # Verify voi cot Expected Result
                self.verify_expected(row["expected_result"], row["tc_id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
