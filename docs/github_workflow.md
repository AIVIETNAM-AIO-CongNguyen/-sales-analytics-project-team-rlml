# GitHub Workflow

Tài liệu này mô tả cách cả team làm việc trên GitHub để hạn chế conflict.

## 1. Nhánh chính

```text
main     -> bản ổn định để nộp
develop  -> bản đang tích hợp trong quá trình làm
```

## 2. Nhánh chức năng

Mỗi người làm việc trên một branch riêng:

```text
feature/project-setup
feature/revenue-analysis
feature/aov-analysis
feature/dashboard
feature/report
```

## 3. Quy trình làm việc hằng ngày

```text
1. Pull code mới nhất từ develop.
2. Tạo hoặc chuyển sang branch của mình.
3. Code trong phạm vi file được giao.
4. Commit với message rõ ràng.
5. Push branch lên GitHub.
6. Tạo Pull Request vào develop.
7. Leader review rồi merge.
```

## 4. Quy tắc tránh conflict

- Không chỉnh file của người khác nếu chưa báo trước.
- Dashboard chỉ gọi hàm từ `src/analysis`, không tự viết lại SQL dài trong app.
- Người làm analysis cần thống nhất tên hàm trước với người làm dashboard.
- Leader là người merge cuối vào `develop` và `main`.

## 5. Commit message đề xuất

```text
feat: thêm chức năng mới
fix: sửa lỗi
docs: cập nhật tài liệu
refactor: chỉnh code không đổi chức năng
test: thêm hoặc sửa test
chore: cập nhật cấu hình hoặc file phụ trợ
```

Ví dụ:

```text
feat: add revenue analysis placeholders
feat: add aov analysis queries
fix: correct database path
docs: update KPI definition
```
