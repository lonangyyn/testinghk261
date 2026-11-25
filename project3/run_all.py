"""Chay tat ca test trong 1 thu muc.
    python run_all.py              -> chay level1 + level2 + nonfunctional
    python run_all.py level1       -> chi chay level1
    python run_all.py level1 F003  -> chi chay file co chu F003 trong ten
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.append(ROOT)

folders = ["level1", "level2", "nonfunctional"]
if len(sys.argv) > 1:
    folders = [sys.argv[1]]
keyword = sys.argv[2] if len(sys.argv) > 2 else ""

suite = unittest.TestSuite()
for folder in folders:
    pattern = "*%s*.py" % keyword if keyword else ("NF_*.py" if folder == "nonfunctional" else "test_*.py")
    suite.addTests(unittest.defaultTestLoader.discover(os.path.join(ROOT, folder), pattern=pattern,
                                                       top_level_dir=os.path.join(ROOT, folder)))

result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
