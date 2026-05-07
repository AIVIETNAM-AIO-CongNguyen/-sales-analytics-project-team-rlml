# Sales Analytics Project

Project này dùng để phân tích dữ liệu bán hàng từ database SQLite `sales_analysis.db`.

## 1. Mục tiêu

Phân tích các KPI chính:

- Revenue
- AOV
- Revenue theo ngày / tháng / năm
- Revenue theo Region / Product / Reseller / Salesperson
- AOV theo Region / Reseller / Salesperson
- Target vs Actual nếu còn thời gian

## 2. Công thức thống nhất

```text
Revenue = SUM(Sales)
AOV = SUM(Sales) / COUNT(DISTINCT SalesOrderNumber)
```

## 3. Cấu trúc thư mục

```text
data/       -> dữ liệu gốc và dữ liệu đã xử lý
notebooks/  -> notebook khám phá và thử nghiệm phân tích
sql/        -> truy vấn SQL theo từng nhóm KPI
src/        -> code xử lý dữ liệu, phân tích, visualization
app/        -> dashboard, dự kiến dùng Streamlit
reports/    -> báo cáo cuối và hình ảnh biểu đồ
tests/      -> kiểm thử các hàm phân tích
docs/       -> tài liệu mô tả database, KPI, GitHub workflow
```

## 4. Cách làm việc đề xuất

1. Leader push project skeleton lên GitHub.
2. Tạo branch `develop` từ `main`.
3. Mỗi thành viên tạo branch riêng từ `develop`.
4. Làm xong thì tạo Pull Request vào `develop`.
5. Leader review và merge.
6. Cuối cùng merge `develop` vào `main` để nộp.

## 5. Cách cài môi trường sau khi có code

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Trên Windows PowerShell:

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 6. Cách chạy dashboard sau khi team đã code

```bash
streamlit run app/main.py
```

## 7. Phân công nhanh

| Vai trò | Phụ trách chính |
|---|---|
| Leader | Repo, cấu trúc project, review PR, merge, kiểm tra bản cuối |
| Thành viên 2 | Revenue analysis |
| Thành viên 3 | AOV, Reseller, Salesperson analysis |
| Thành viên 4 | Dashboard, visualization, report hình ảnh |

## 8. Tài liệu cần đọc trước khi code

- `docs/database_description.md`
- `docs/kpi_definition.md`
- `docs/github_workflow.md`
- `docs/task_plan_3_days.md`

## 9. Trạng thái hiện tại

Đây là bản skeleton chuẩn để push lên GitHub. Các file code hiện chỉ có ghi chú tiếng Việt, chưa có logic xử lý chính thức.
