# Project 3 – Data-driven Automation Testing & Non-functional Testing (Moodle)

Python 3 + Selenium 4 (bản mới nhất) + `unittest`. Dữ liệu test để trong file `.csv` (mở/sửa bằng Excel được).

## Phân công

| Feature | Tester | Level 1 | Level 2 | Non-functional (gợi ý) |
|---|---|---|---|---|
| F001 Create Course | Đoàn Thị Hương Lan | `level1/test_F001_create_course.py` | `level2/test_F001_create_course.py` | Performance |
| F002 Add New User | Bùi Thị Ngọc Huyền | `level1/test_F002_add_new_user.py` | `level2/test_F002_add_new_user.py` | Security |
| F003 Create Assignment | Nguyễn Thị Kim Loan | `level1/test_F003_create_assignment.py` | `level2/test_F003_create_assignment.py` | Performance |
| F004 Create Quiz | Lê Hoàng Thảo Nhi | `level1/test_F004_create_quiz.py` | `level2/test_F004_create_quiz.py` | Compatibility |
| F005 Create Forum | Nguyễn Song Minh Luân | `level1/test_F005_create_forum.py` | `level2/test_F005_create_forum.py` | Usability / Responsive |

Mỗi người **chỉ sửa file của mình** + file data của mình. Folder `common/` là code dùng chung, sửa thì báo cả nhóm.

## Cấu trúc

```
project3/
├── config.py               # URL Moodle, tài khoản, course id, trình duyệt  <-- sửa trước khi chạy
├── requirements.txt
├── run_all.py              # chạy hết / chạy theo folder
├── common/
│   ├── base_test.py        # MoodleBaseTest: mở browser, login, type_text, set_date, verify_expected...
│   ├── data_reader.py      # đọc .csv / .xlsx, xử lý {a*1333}, { *3}, {RAND}
│   └── level2_runner.py    # engine cho level 2 (đọc locator + data)
├── level1/                 # Level 1: data-driven, locator viết trong code
│   ├── data/F00x_*.csv
│   └── test_F00x_*.py
├── level2/                 # Level 2: data + URL + locator đều lấy từ file
│   ├── data/F00x_*_data.csv
│   ├── data/F00x_*_locators.csv
│   └── test_F00x_*.py
└── nonfunctional/          # mỗi người ít nhất 1 NFR
    └── NF_F00x_*.py
```

## Cài đặt & chạy

```bash
cd project3
pip install -r requirements.txt
# sửa config.py: ADMIN_PASS, TEACHER_PASS, COURSE_ID_SHARED, COURSE_ID_FORUM

python level1/test_F003_create_assignment.py     # chạy 1 file
python run_all.py level1                         # chạy cả level 1
python run_all.py level2 F003                    # chỉ chạy file có "F003" trong level 2
python run_all.py                                # chạy tất cả
```

Selenium 4 tự tải ChromeDriver / EdgeDriver, không cần tải tay.

## Việc mỗi người cần làm

### Bước 1 – Level 1 (5 điểm)
1. Chọn các test case trong file Project #2 **giống nhau về các bước, chỉ khác dữ liệu** (vd: các case về Name rỗng / 1 ký tự / max / max+1 / khoảng trắng).
2. Thêm mỗi test case thành 1 dòng trong `level1/data/F00x_*.csv`, **có cột `expected_result`**. File đã có sẵn vài dòng mẫu lấy từ Project #2.
3. Nếu test case cần thêm trường (ngày, grade, checkbox, ...): thêm cột vào CSV, rồi thêm 1 dòng code ở chỗ `# TODO` trong file test.
4. Chạy thử, sửa `expected_result` cho **đúng nguyên văn** câu Moodle hiển thị (các câu lỗi trong file mẫu là đoán theo Moodle tiếng Anh, **phải chạy thật để xác nhận**).
5. Mục tiêu: phủ **hết** test case của mình trong Project #2 (rubric: “Good and all” = 5đ).

### Bước 2 – Level 2 (2 điểm)
- Script không ghi cứng URL / id element. Mọi thứ nằm trong 2 file:
  - `F00x_*_locators.csv`: `name,by,value,type`
    - `by`: `id | name | css | xpath | link`
    - `type`: `text | password | select | checkbox | date | editor | button`
    - với `date`, cột `value` là prefix của Moodle (vd `duedate` → `id_duedate_day`, `id_duedate_month`...)
  - `F00x_*_data.csv`: `tc_id, tc_name, url, <tên các locator>..., click, expected_result`
- Thêm trường mới = thêm 1 dòng vào locators + 1 cột trùng tên trong data. **Không cần sửa code.**
- Trong level 2: ô trống = bỏ qua, `{EMPTY}` = xóa trắng ô đó.
- Course id trong cột `url` (`course=2`, `course=3`) là giá trị mẫu, nhớ sửa lại cho đúng máy.

### Bước 3 – Non-functional (2 điểm, ≥ 1 NFR / người)
- File trong `nonfunctional/` đang có `@unittest.skip("TODO ...")` → làm xong thì xóa dòng skip.
- Loại NFR trong file chỉ là **gợi ý**, mỗi người có thể đổi. Trong report phải ghi: **loại test, cách test (approach), công cụ**.

## Quy ước dữ liệu trong file CSV

| Ghi trong ô | Ý nghĩa |
|---|---|
| `{a*1333}` | chuỗi `a` lặp 1333 lần (test BVA độ dài) |
| `{ *3}` | 3 dấu cách (test tên chỉ có khoảng trắng – Excel hay tự xóa dấu cách) |
| `{RAND}` | số ngẫu nhiên 5 chữ số, dùng cho short name / username / email để chạy lại không bị trùng |
| `dd/mm/yyyy HH:MM` | ngày giờ cho cột kiểu ngày; `off` = tắt ngày; trống = giữ mặc định |
| `yes` / `no` | checkbox |
| `#TC-...` ở cột `tc_id` | tạm bỏ qua dòng đó |
| `expected_result` có `\|` | nhiều đoạn text, tất cả phải xuất hiện trên trang |

> Mở CSV bằng Excel: khi **Save** chọn đúng `CSV UTF-8 (Comma delimited)` để không mất dấu tiếng Việt.

## Lưu ý
- Các test tạo dữ liệu thật trên Moodle (course, user, activity). Nên dọn sau khi chạy (vd: xóa course có tiền tố `cc_`).
- Test case cần dữ liệu có sẵn (vd TC-001-005 cần course short name `cc_dup`) → tạo trước bằng tay.
- Ảnh chụp màn hình (`self.screenshot(...)`) lưu ở `project3/screenshots/`.

## Nộp bài
- Nộp file **.py + file data**, KHÔNG nộp file Katalon.
- Level 1 và Level 2 để riêng folder, nén chung 1 file `.zip`.
- Report `.pdf`: phân công + đóng góp, mô tả NFR (loại / cách test / công cụ), và mục **"AI Usage Declaration"**.
  Khung code này được tạo với sự hỗ trợ của AI (Claude Code) → phải khai báo trong mục này: tên công cụ, prompt đã dùng, và các gợi ý/nhận xét của AI.
