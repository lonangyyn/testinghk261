"""NF - F001 Create Course  |  Tester: Doan Thi Huong Lan
Loai NFR (goi y): PERFORMANCE - thoi gian phan hoi
Yeu cau: form "Add a new course" tai xong <= 3 giay; luu course <= 3 giay (trung binh 5 lan do)
Cong cu: Selenium + Navigation Timing API cua trinh duyet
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


class NFCreateCoursePerformance(MoodleBaseTest):

    @unittest.skip("TODO (Lan): xoa dong nay khi lam xong")
    def test_open_form_response_time(self):
        times = []
        for i in range(RUNS):
            t = self.measure_page_load("/course/edit.php?category=1")
            print("Lan %d: %.2fs" % (i + 1, t))
            times.append(t)
        avg = sum(times) / len(times)
        print("Trung binh: %.2fs" % avg)
        self.assertLessEqual(avg, MAX_SECONDS)

    @unittest.skip("TODO (Lan)")
    def test_save_course_response_time(self):
        # 1. mo form, dien full name / short name (dung {RAND} hoac time.time() cho short name)
        # 2. start = time.time(); bam id_saveanddisplay
        # 3. cho den khi trang course hien (vd tim h1 chua full name) -> end = time.time()
        # 4. assert end - start <= MAX_SECONDS
        pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
