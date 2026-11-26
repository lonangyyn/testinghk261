# F003 - Create Assignment - Nguyen Thi Kim Loan
# NFR: Performance - mo form va luu assignment phai <= 3s (trung binh 5 lan)
import os
import sys
import time
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import config
from common.base_test import MoodleBaseTest

MAX_SECONDS = 3.0
RUNS = 5
FORM_URL = "/course/modedit.php?add=assign&type=&course=%s&section=0&return=0&sr=0" % config.COURSE_ID_SHARED


class NFCreateAssignmentPerformance(MoodleBaseTest):
    USERNAME = config.TEACHER_USER
    PASSWORD = config.TEACHER_PASS

    def test_open_form_time(self):
        self.open(FORM_URL)
        times = []
        for i in range(RUNS):
            times.append(self.measure_page_load(FORM_URL))
            print("Lan %d: %.2fs" % (i + 1, times[-1]))
        avg = sum(times) / len(times)
        print("Trung binh: %.2fs" % avg)
        self.assertLessEqual(avg, MAX_SECONDS)

    def test_save_assignment_time(self):
        times = []
        for i in range(RUNS):
            name = "NF_Assign_%d_%d" % (int(time.time()), i)
            self.open(FORM_URL)
            self.type_text(By.ID, "id_name", name)
            btn = self.driver.find_element(By.ID, "id_submitbutton2")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)

            start = time.time()
            self.driver.execute_script("arguments[0].click();", btn)
            WebDriverWait(self.driver, 30).until(
                EC.visibility_of_element_located((By.PARTIAL_LINK_TEXT, name)))
            times.append(time.time() - start)
            print("Lan %d: %.2fs" % (i + 1, times[-1]))

        avg = sum(times) / len(times)
        print("Trung binh: %.2fs, max: %.2fs" % (avg, max(times)))
        self.assertLessEqual(avg, MAX_SECONDS)
        self.assertLessEqual(max(times), 2 * MAX_SECONDS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
