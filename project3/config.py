# Cau hinh chung cho ca nhom - moi nguoi sua lai cho dung may minh
# (KHONG commit mat khau that len git neu repo public)

BASE_URL = "http://127.0.0.1:9501"

# Tai khoan admin (dung cho Create Course, Add New User)
ADMIN_USER = "admin"
ADMIN_PASS = "CHANGE_ME"

# Tai khoan teacher (dung cho Assignment, Quiz, Forum)
TEACHER_USER = "shared_teacher"
TEACHER_PASS = "CHANGE_ME"

# ID cua course dung de test (xem tren URL: /course/view.php?id=...)
COURSE_ID_SHARED = 2   # TODO: "Shared Sample Course" - Assignment, Quiz
COURSE_ID_FORUM = 3    # TODO: "Forum Testing P2" - Forum

# Trinh duyet: "chrome", "edge" hoac "firefox"
BROWSER = "chrome"
HEADLESS = False

IMPLICIT_WAIT = 5      # giay
