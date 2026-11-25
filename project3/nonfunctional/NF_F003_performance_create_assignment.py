"""NF - F003 Create Assignment  |  Tester: Nguyen Thi Kim Loan
Loai NFR (goi y): PERFORMANCE - thoi gian luu Assignment
Yeu cau: tu luc bam "Save and return to course" den khi trang course hien ra <= 3 giay (trung binh 5 lan)
Cong cu: Selenium + time.time()
"""
import os
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By  # noqa: E402,F401

import config  # noqa: E402,F401
from common.base_test import MoodleBaseTest, create_driver  # noqa: E402,F401

MAX_SECONDS = 3.0
RUNS = 5


class NFCreateAssignmentPerformance(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    @unittest.skip("TODO (Loan): xoa dong nay khi lam xong")
    def test_save_assignment_response_time(self):
        times = []
        for i in range(RUNS):
            name = "NF_Assign_%d" % int(time.time())
            self.open_add_activity_form("assign", config.COURSE_ID_SHARED)
            self.type_text(By.ID, "id_name", name)
            start = time.time()
            self.click(By.ID, "id_submitbutton2")
            # TODO: cho den khi ten assignment xuat hien tren trang course
            #       (implicit wait da co, find_element se tu doi)
            self.driver.find_element(By.PARTIAL_LINK_TEXT, name)
            times.append(time.time() - start)
            print("Lan %d: %.2fs" % (i + 1, times[-1]))
        self.assertLessEqual(sum(times) / len(times), MAX_SECONDS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
