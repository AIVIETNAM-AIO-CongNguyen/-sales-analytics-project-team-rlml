# KPI Definition

Tài liệu này dùng để thống nhất công thức giữa các thành viên. Mọi truy vấn và biểu đồ phải dùng cùng một định nghĩa KPI.

## 1. Revenue

Công thức:

```text
Revenue = SUM(Sales)
```

Ý nghĩa:
- Tổng tiền bán được trong một phạm vi phân tích.
- Có thể phân tích theo ngày, tháng, năm, region, product, reseller, salesperson.

## 2. AOV

Công thức:

```text
AOV = SUM(Sales) / COUNT(DISTINCT SalesOrderNumber)
```

Ý nghĩa:
- Giá trị trung bình của một đơn hàng.
- AOV cao cho thấy đơn hàng có giá trị lớn hơn.

Lưu ý rất quan trọng:
- Không dùng `COUNT(*)` nếu một đơn hàng có nhiều dòng sản phẩm.
- Nên dùng `COUNT(DISTINCT SalesOrderNumber)` để đếm số đơn hàng thật.

## 3. Profit nếu làm thêm

Công thức:

```text
Profit = SUM(Sales - Cost)
```

Mức ưu tiên:
- Đây là phần mở rộng, làm sau Revenue và AOV.

## 4. Target Variance nếu làm thêm

Công thức:

```text
Variance = ActualSales - Target
```

Ý nghĩa:
- Dương: vượt target.
- Âm: chưa đạt target.
