# Database Description

Tài liệu này mô tả vai trò của các bảng trong `sales_analysis.db`.

## Bảng chính

| Bảng / View | Vai trò |
|---|---|
| Sales | Bảng giao dịch chính, dùng để tính Revenue, AOV, Quantity, Cost |
| Product | Thông tin sản phẩm, category, subcategory |
| Region | Thông tin khu vực bán hàng |
| Reseller | Thông tin đại lý / khách hàng |
| Salesperson | Thông tin nhân viên bán hàng |
| SalespersonRegion | Quan hệ nhân viên bán hàng với khu vực |
| Targets | Chỉ tiêu bán hàng theo nhân viên và tháng |
| v_sales_detail | View đã join sẵn để phân tích nhanh theo product, region, reseller, salesperson |
| v_monthly_sales_vs_target | View hỗ trợ so sánh doanh số thực tế với target |

## Bảng nên dùng theo bài toán

| Bài toán | Bảng / View nên dùng |
|---|---|
| Revenue tổng | Sales |
| Revenue theo thời gian | Sales |
| Revenue theo Product / Region / Reseller / Salesperson | v_sales_detail |
| AOV tổng | Sales |
| AOV theo Product / Region / Reseller / Salesperson | v_sales_detail |
| Target vs Actual | v_monthly_sales_vs_target |

## Lưu ý
- Không chỉnh sửa database gốc.
- Trước khi phân tích, cần kiểm tra tên cột thực tế trong notebook `01_database_exploration.ipynb`.
- Nếu phát hiện cột hoặc bảng khác với tài liệu này, cập nhật lại tài liệu ngay.
