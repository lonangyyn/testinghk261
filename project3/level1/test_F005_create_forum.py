"""F005 - Create Forum  |  Tester: Nguyen Song Minh Luan
Level 1: data-driven - data/F005_create_forum.csv
Chay:  python level1/test_F005_create_forum.py
"""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402

import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, parse_value, read_data  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F005_create_forum.csv")

BUTTONS = {
    "save_return": "id_submitbutton2",
    "save_display": "id_submitbutton",
    "cancel": "id_cancel",
}


class TestCreateForum(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def test_create_forum(self):
        for row in read_data(DATA_FILE):
            with self.subTest(tc_id=row["tc_id"]):
                print("Running", row["tc_id"], "-", row["tc_name"])
                # Step 1-2: course "Forum Testing P2" -> Add Forum
                self.open_add_activity_form("forum", config.COURSE_ID_FORUM)

                # Step 3
                self.type_text(By.ID, "id_name", parse_value(row["forum_name"]))
                self.select_by_text(By.ID, "id_type", row.get("forum_type", ""))

                # TODO (Luan): them cot cho cac test case con lai, vd:
                #   due date / cut-off  -> self.set_date("duedate", row["due_date"]); self.set_date("cutoffdate", ...)
                #   max attachments     -> self.select_by_text(By.ID, "id_maxattachments", row["max_attachments"])
                #   subscription mode   -> self.select_by_text(By.ID, "id_forcesubscribe", row["subscription"])

                # Step 4
                self.click(By.ID, BUTTONS[row["button"]])
                self.verify_expected(row["expected_result"], row["tc_id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
