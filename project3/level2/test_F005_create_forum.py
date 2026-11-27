"""F005 Level 2: Forum data, URLs and element locators all come from CSV.

Run from project3: python level2/test_F005_create_forum.py
"""

import os
import sys
import unittest
from uuid import uuid4

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from common.base_test import MoodleBaseTest  # noqa: E402
from common.data_reader import data_path, read_data, read_locators  # noqa: E402
from level1.test_F005_create_forum import ForumFlow  # noqa: E402

DATA_FILE = data_path(__file__, "data", "F005_create_forum_data.csv")
LOCATOR_FILE = data_path(__file__, "data", "F005_create_forum_locators.csv")


class TestCreateForumLevel2(ForumFlow, MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def setUp(self):
        super().setUp()
        self._ensure_authenticated(self.USERNAME, self.PASSWORD, already_tried=True)
        self.locators = read_locators(LOCATOR_FILE)
        self.field_order = tuple(
            key for key, item in self.locators.items()
            if item["type"] in {"text", "select", "checkbox", "date", "editor", "radio"}
        )
        self.current_role = "teacher"
        self.run_token = uuid4().hex[:10]

    def _open_form(self, row):
        self.open(row["url"])

    def _open_course(self, row):
        self.open(row["course_url"])

    def test_create_forum_level2(self):
        rows = read_data(DATA_FILE)
        self.assertEqual(39, len(rows), "F005 Level 2 CSV must contain 39 cases")
        required = set(self.field_order) | {
            "save_return", "save_display", "cancel", "forum_links",
            "settings_tab", "edit_mode", "add_activity",
        }
        self.assertFalse(required - self.locators.keys(),
                         "Missing locator(s): %s" % sorted(required - self.locators.keys()))
        for row in rows:
            with self.subTest(tc_id=row["tc_id"]):
                self.assertTrue(row.get("url") and row.get("course_url"),
                                "[%s] URL is required in Level 2 data" % row["tc_id"])
                try:
                    self.run_case(row)
                except Exception:
                    self.screenshot(row["tc_id"])
                    raise


if __name__ == "__main__":
    unittest.main(verbosity=2)
