# Từ điển dữ liệu (`sec_genai`)

Tài liệu này mô tả cấu trúc dữ liệu trước và sau bước làm sạch trong pipeline `sec_genai`, các bảng ánh xạ chuẩn hóa từ `cau_hinh.yaml` và quy tắc xử lý 4 nhóm khuyết tật dữ liệu SEC XBRL.

---

## 1. Tổng quan nguồn dữ liệu & đường dẫn

| Nguồn / Giai đoạn | Đường dẫn cấu hình | Thành phần xử lý | Nội dung chính |
| :--- | :--- | :--- | :--- |
| **SEC EDGAR CompanyFacts (`us-gaap`)** | `data/raw/facts` | `NapSecFacts` | Các quan sát tài chính gốc theo thẻ XBRL (`tag`), đơn vị (`unit`), loại báo cáo (`form`), kỳ kế toán (`start`, `end`), ngày nộp (`filed`) và giá trị (`val`). |
| **SEC EDGAR EFTS** | `data/raw/efts` | `NapSecEfts` | Đếm số hồ sơ (`10-K`, `10-Q`, `8-K`) đề cập cụm từ `"generative AI"`, `"GenAI"`, `"large language model"` theo `(cik, nam_nop)` sau khi khử trùng `adsh`. |
| **S&P 500 GICS** | `data/raw/sp500_constituents.csv` | `NapSp500Csv` | Danh mục định danh doanh nghiệp (`CIK`, `Symbol`, `Security`) và phân ngành chuẩn GICS (`GICS Sector`, `GICS Sub-Industry`). |
| **Dữ liệu hợp nhất thô** | `data/interim/hop_nhat_tho.csv` | `BoHopNhatNguon` | Bảng ghép 3 nguồn gồm 17 cột (`cot_hop_nhat`), chưa làm sạch. |
| **Dữ liệu sau làm sạch** | `data/processed/du_lieu_sach.csv` | `BoLamSach` | Bảng phân tích cuối gồm 12 cột (`cot_sach`), đã chuẩn hóa và khử trùng. |

---

## 2. Bảng dữ liệu hợp nhất thô (`cot_hop_nhat`)
*Đầu ra của `BoHopNhatNguon.hop_nhat()` và là đầu vào của `BoLamSach.xu_ly()`.*

| Tên cột | Kiểu dữ liệu | Nguồn | Mô tả | Ví dụ |
| :--- | :--- | :--- | :--- | :--- |
| `cik` | `str` (10 ký tự) | SEC / S&P 500 | Mã định danh doanh nghiệp SEC đã đệm số `0` ở đầu | `0000789019` |
| `symbol` | `str` | S&P 500 / tên tệp | Mã chứng khoán doanh nghiệp | `MSFT`, `NVDA` |
| `ten_cong_ty` | `str` | S&P 500 | Tên đầy đủ của doanh nghiệp | `Microsoft Corp.` |
| `gics_sector` | `str` | S&P 500 | Nhóm ngành cấp 1 theo chuẩn GICS | `Information Technology` |
| `gics_sub_industry` | `str` | S&P 500 | Phân ngành chi tiết theo chuẩn GICS | `Systems Software` |
| `nhom_nganh` | `str` | Ánh xạ cấu hình | Nhóm ngành phân tích ánh xạ từ `gics_sub_industry` | *(điền theo `cau_hinh.yaml`)* |
| `tag` | `str` | SEC Facts | Tên thẻ XBRL gốc thuộc nhánh `us-gaap` | `Revenues` |
| `unit` | `str` | SEC Facts | Đơn vị đo gốc (chưa chuẩn hóa chữ hoa/thường) | `USD`, `usd` |
| `form` | `str` | SEC Facts | Loại hồ sơ nộp SEC | `10-K`, `10-Q` |
| `fy` | `int` / `float` | SEC Facts | Năm tài chính ghi trên hồ sơ gốc | `2023` |
| `fp` | `str` | SEC Facts | Kỳ báo cáo trên hồ sơ gốc | `FY`, `Q1` |
| `start` | `str` (YYYY-MM-DD) | SEC Facts | Ngày bắt đầu kỳ kế toán (có thể thiếu hoặc sai định dạng) | `2022-07-01` |
| `end` | `str` (YYYY-MM-DD) | SEC Facts | Ngày kết thúc kỳ kế toán (có thể chứa ngày lỗi như `2199-12-31`) | `2023-06-30` |
| `filed` | `str` (YYYY-MM-DD) | SEC Facts | Ngày nộp hồ sơ lên SEC | `2023-07-27` |
| `val` | `float` / `object` | SEC Facts | Giá trị chỉ tiêu tài chính gốc (có thể chứa chuỗi lỗi) | `245122.0` |
| `so_ho_so_genai_nam` | `int` | SEC EFTS | Số hồ sơ nhắc GenAI của doanh nghiệp trong năm tương ứng | `3` |
| `tong_ho_so_genai_23_26` | `int` | SEC EFTS | Tổng số hồ sơ nhắc GenAI giai đoạn 2023–2026 của doanh nghiệp | `12` |

---

## 3. Bảng dữ liệu sau làm sạch (`cot_sach`)
*Đầu ra của `BoLamSach.xu_ly()` / `lam_sach(df)`.*

| Tên cột | Kiểu dữ liệu | Miền giá trị / Quy ước | Mô tả |
| :--- | :--- | :--- | :--- |
| `cik` | `str` | 10 chữ số | Mã CIK định danh doanh nghiệp |
| `symbol` | `str` | Chuỗi không rỗng | Mã chứng khoán |
| `ten_cong_ty` | `str` | Chuỗi | Tên công ty |
| `gics_sector` | `str` | Chuỗi | Ngành cấp 1 GICS |
| `gics_sub_industry` | `str` | Chuỗi | Phân ngành GICS |
| `nhom_nganh` | `str` | Theo `anh_xa_nhom_nganh` | Nhóm ngành phục vụ phân tích |
| `chi_tieu` | `str` | `revenue`, `rd`, `capex`, `net_income` | Tên chỉ tiêu tài chính chuẩn hóa từ thẻ XBRL (`tag`) |
| `nam_tai_chinh` | `int` | `2018..2026` | Năm tài chính xác định theo ngày giữa kỳ `start + (end - start) / 2` (hỗ trợ năm 53 tuần) |
| `giai_doan` | `str` | `2018-2022`, `2023-2026` | Giai đoạn trước và trong làn sóng GenAI |
| `unit` | `str` | `usd` | Đơn vị đã chuẩn hóa về chữ thường, bỏ khoảng trắng |
| `val` | `float` | Số thực hợp lệ, không `NaN` | Giá trị chỉ tiêu tài chính đã ép kiểu số |
| `so_ho_so_genai_nam` | `int` | `>= 0` | Số hồ sơ GenAI trong năm |
| `tong_ho_so_genai_23_26` | `int` | `>= 0` | Tổng số hồ sơ GenAI giai đoạn 2023–2026 |

*(Lưu ý: đối chiếu lại đúng danh sách và thứ tự cột theo khóa `cot_hop_nhat` và `cot_sach` trong `cau_hinh.yaml`.)*

---

## 4. Quy tắc làm sạch 4 nhóm khuyết tật XBRL & chỉ số thống kê
Hàm `thong_ke_lam_sach(truoc, sau)` và thuộc tính `BoLamSach.bao_cao_gan_nhat` trả về từ điển gồm đúng 4 khóa số nguyên (`int`):

| Khóa thống kê | Nhóm khuyết tật XBRL | Cách phát hiện và xử lý trong `BoLamSach.xu_ly` |
| :--- | :--- | :--- |
| `gia_tri_thieu` | Giá trị thiếu (`NaN`/`NA`) | Đếm số dòng bị thiếu ở ít nhất một trong 3 cột `start`, `end`, `val` ở bảng đầu vào; loại bỏ các dòng thiếu ở bước lọc kỳ. |
| `kieu_sai` | Sai kiểu dữ liệu & ngày lỗi | Ép kiểu `val` sang số và `start`, `end`, `filed` sang `datetime` (`errors="coerce"`). Đếm các dòng có giá trị gốc khác rỗng nhưng ép kiểu lỗi, hoặc ngày `start`/`end` nằm ngoài `[2017, 2026]` (ví dụ `2199-12-31`), sau đó loại bỏ dòng ngày lỗi. |
| `danh_muc_chuan_hoa` | Danh mục/đơn vị chưa chuẩn | Đếm số dòng có `unit` khác dạng chuẩn hóa (`strip().lower()`). Chuyển `unit` về chữ thường, lọc giữ đơn vị hợp lệ (`usd`) và ánh xạ `tag` XBRL về 4 chỉ tiêu chuẩn (`revenue`, `rd`, `capex`, `net_income`). |
| `ban_ghi_trung` | Bản ghi trùng lặp theo kỳ | Sau khi lọc `form == "10-K"`, độ dài kỳ `330–385` ngày và gán `nam_tai_chinh`, sắp xếp theo `(cik, chi_tieu, nam_tai_chinh)` với ngày `filed` sớm nhất trước, rồi đến thứ tự ưu tiên `tag` trong `anh_xa_tag` (tag đứng trước thắng), giữ bản ghi đầu tiên và đếm số dòng bị loại. |
