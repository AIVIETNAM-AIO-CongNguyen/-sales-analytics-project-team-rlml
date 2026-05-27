# Sales Analytics Project

Sales Analytics Project là hệ thống phân tích bán hàng tương tác dựa trên dữ liệu Adventure Works. Dự án sử dụng SQLite cho lớp dữ liệu đã xử lý và Streamlit cho giao diện dashboard nhiều trang. Ngoài các dashboard phân tích KPI, project còn có một trang dự đoán số lượng sản phẩm dựa trên mô hình LightGBM đã huấn luyện.

## Mục tiêu

Project tập trung vào các câu hỏi phân tích và vận hành sau:

- Theo dõi Revenue, Profit và AOV theo thời gian.
- Phân tích doanh thu theo Region, Product, Reseller và Salesperson.
- So sánh Actual Sales với Target của Salesperson.
- Xây dựng một trang dự báo số lượng sản phẩm cho khu vực hoặc reseller cụ thể.

## Điểm nổi bật

- Dashboard Streamlit nhiều trang, có sidebar điều hướng rõ ràng.
- Dữ liệu gốc được đọc từ `data/raw/` và tiền xử lý thành SQLite database tại `data/processed/sales_analysis.db`.
- Pipeline huấn luyện mô hình tách riêng khỏi UI, có thể chạy lại từ đầu.
- Trang Forecast kết nối trực tiếp với model đã lưu trong `src/model/lgbm_demand_model.pkl`.
- Báo cáo kỹ thuật đã phản ánh đúng cấu trúc code, quy trình xử lý dữ liệu và kết quả thực nghiệm.

## Công thức KPI dùng thống nhất

```text
Revenue = SUM(Sales)
AOV = SUM(Sales) / COUNT(DISTINCT SalesOrderNumber)
```

## Cấu trúc thư mục

```text
data/
	raw/         Dữ liệu CSV gốc
	processed/    SQLite database và đầu ra đã làm sạch
	splits/       Train/test cho bài toán dự đoán
app/           Giao diện Streamlit
docs/          Tài liệu mô tả database, KPI và workflow
notebooks/     Notebook khám phá và thử nghiệm
reports/       Báo cáo kỹ thuật và hình minh họa
sql/           Truy vấn SQL theo từng nhóm KPI
src/           Code xử lý dữ liệu, phân tích, training, visualization
tests/         Kiểm thử cho các hàm phân tích
```

## Kiến trúc xử lý

Pipeline của project đi theo luồng sau:

1. Đọc CSV từ `data/raw/`.
2. Tiền xử lý và nạp dữ liệu vào `data/processed/sales_analysis.db`.
3. Tạo bộ dữ liệu train/test theo thứ tự thời gian cho bài toán dự đoán.
4. Huấn luyện LightGBM và lưu model vào `src/model/`.
5. Chạy Streamlit dashboard từ `app/main.py`.

## Công nghệ sử dụng

- Python
- pandas, numpy
- SQLite
- scikit-learn
- LightGBM
- joblib
- Plotly
- Streamlit

## Cài đặt môi trường

Từ thư mục gốc của project, tạo môi trường ảo và cài dependencies:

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

## Hướng dẫn chạy toàn bộ project

Nếu muốn tái tạo toàn bộ luồng xử lý từ dữ liệu thô đến dashboard và forecast, chạy theo thứ tự sau:

### 1. Tiền xử lý dữ liệu

```bash
python -m src.data.preprocess_data
```

Kết quả tạo ra database đã xử lý tại `data/processed/sales_analysis.db`.

### 2. Tạo train/test cho mô hình

```bash
python -m src.data.split_train_test
```

Bước này tạo các file `data/splits/train.csv` và `data/splits/test.csv`.

### 3. Huấn luyện mô hình dự đoán

```bash
python -m src.training.train_lgbm
```

Model sẽ được lưu tại `src/model/lgbm_demand_model.pkl`.

### 4. Mở dashboard Streamlit

```bash
streamlit run app/main.py
```

## Cách sử dụng dashboard

Sau khi mở ứng dụng, bạn dùng sidebar để chuyển giữa các trang chính:

- Overview: dashboard tổng quan với KPI cards và các biểu đồ chính.
- Product Analysis: phân tích theo category, subcategory và sản phẩm.
- Reseller Analysis: phân tích theo kênh reseller, biên lợi nhuận và phân phối doanh thu.
- Salesperson Analysis: so sánh Actual Sales và Target theo năm, vùng và người bán.
- Forecast: dự đoán số lượng sản phẩm theo khu vực hoặc reseller.

Với trang Forecast, người dùng có thể chọn phạm vi dự báo, sau đó hệ thống sẽ dùng các đặc trưng lịch sử như lag features và rolling mean để sinh dự báo cho các tháng tiếp theo.

## Dữ liệu đầu vào

Dữ liệu gốc của project gồm các file CSV trong `data/raw/`:

- `Product.csv`
- `Region.csv`
- `Reseller.csv`
- `Sales.csv`
- `Salesperson.csv`
- `SalespersonRegion.csv`
- `Targets.csv`

## Các đầu ra quan trọng

- `data/processed/sales_analysis.db`: database phục vụ dashboard.
- `data/splits/train.csv` và `data/splits/test.csv`: dữ liệu train/test cho mô hình.
- `src/model/lgbm_demand_model.pkl`: model dự đoán số lượng sản phẩm.

## Tài liệu tham khảo trong project

- `docs/database_description.md`
- `docs/kpi_definition.md`
- `docs/github_workflow.md`
- `docs/task_plan_3_days.md`
- `reports/technical_report.tex`

## Trạng thái hiện tại

Project đã có đầy đủ pipeline phân tích, dashboard và trang dự đoán. README này phản ánh cấu trúc và cách chạy thực tế của code hiện tại, nên có thể dùng làm tài liệu hướng dẫn cho cả người mới lẫn thành viên trong nhóm.
