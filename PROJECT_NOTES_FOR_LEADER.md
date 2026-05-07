# Notes for Leader

Đây là bản project skeleton đã sẵn sàng push lên GitHub.

## Việc cần làm ngay sau khi giải nén

```bash
cd sales-analytics-project
git init
git add .
git commit -m "chore: initialize sales analytics project structure"
git branch -M main
git remote add origin <github-repo-url>
git push -u origin main
```

Sau đó tạo branch develop:

```bash
git checkout -b develop
git push -u origin develop
```

## Nhắc team

- Đọc `docs/kpi_definition.md` trước khi code.
- Không sửa database gốc.
- Không push trực tiếp vào `main`.
- Mỗi người làm một branch riêng.
