# Task Plan 3 Days

Kế hoạch này dùng ngay sau khi push project skeleton lên GitHub.

| Thời điểm | Leader | Thành viên 2 - Revenue | Thành viên 3 - AOV / Reseller / Salesperson | Thành viên 4 - Dashboard / Report | Output cần có |
|---|---|---|---|---|---|
| Ngày 1 - Sáng | Tạo repo, push skeleton, tạo branch `develop`, phân quyền và hướng dẫn workflow | Pull repo, đọc `database_description.md`, kiểm tra notebook Revenue | Pull repo, đọc `kpi_definition.md`, kiểm tra notebook AOV | Pull repo, kiểm tra cấu trúc `app/` và `src/visualization/` | Cả team clone được repo và hiểu file mình phụ trách |
| Ngày 1 - Chiều | Kiểm tra database nằm đúng `data/raw/`, thống nhất tên hàm cần bàn giao | Viết nháp SQL Revenue trong `sql/02_revenue_queries.sql` | Viết nháp SQL AOV trong `sql/03_aov_queries.sql` | Lên layout dashboard: Overview, Revenue, AOV, Salesperson | Có SQL nháp và layout dashboard nháp |
| Ngày 1 - Tối | Review Pull Request đầu tiên, merge các ghi chú / SQL nháp vào `develop` | Test SQL Revenue trong notebook | Test SQL AOV trong notebook | Chuẩn bị khung giao diện hoặc wireframe | `develop` có bản làm việc ngày 1 |
| Ngày 2 - Sáng | Kiểm tra conflict, nhắc team pull `develop` mới nhất | Chuyển SQL Revenue thành hàm trong `src/analysis/revenue_analysis.py` | Chuyển SQL AOV / Reseller / Salesperson thành hàm trong `src/analysis/aov_analysis.py` | Chuẩn bị gọi hàm analysis từ dashboard | Các hàm analysis bản đầu |
| Ngày 2 - Chiều | Review output của các hàm, chuẩn hóa tên cột trả về | Hoàn thiện Revenue theo ngày / tháng / năm / region / product | Hoàn thiện AOV theo region / reseller / salesperson | Tích hợp biểu đồ Revenue và AOV | Dashboard bắt đầu hiển thị dữ liệu thật |
| Ngày 2 - Tối | Merge code ổn định vào `develop`, ghi issue lỗi còn lại | Viết nhận xét ngắn cho Revenue vào `reports/final_report.md` | Viết nhận xét ngắn cho AOV / Reseller / Salesperson | Chụp ảnh dashboard nếu cần, lưu vào `reports/figures/` | Bản demo chạy được |
| Ngày 3 - Sáng | Test clone mới, chạy project từ đầu theo README | Sửa lỗi số liệu Revenue nếu có | Sửa lỗi số liệu AOV nếu có | Làm đẹp dashboard, format bảng và biểu đồ | Bản gần hoàn thiện |
| Ngày 3 - Chiều | Merge `develop` vào `main`, kiểm tra repo sạch | Hoàn thiện insight Revenue | Hoàn thiện insight AOV / Salesperson | Hoàn thiện report hình ảnh / trình bày | Bản nộp cuối |
| Ngày 3 - Tối | Tổng duyệt, chuẩn bị link GitHub và hướng dẫn thuyết trình | Hỗ trợ kiểm tra câu hỏi Revenue | Hỗ trợ kiểm tra câu hỏi AOV | Hỗ trợ demo dashboard | Project sẵn sàng nộp / thuyết trình |

## Quy tắc quản lý nhanh

- Mỗi người chỉ sửa đúng nhóm file được giao.
- Mỗi ngày tối thiểu 1 lần push code.
- Không merge trực tiếp vào `main`.
- Trước khi push, tự chạy lại phần mình làm.
- Leader kiểm tra cuối cùng bằng cách clone project sang thư mục mới và chạy theo README.
