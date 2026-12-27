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

## 2. Bảng dữ liệu hợp nhất thô (`cot_hop_nhat` — 17 cột)

- **Tạo bởi:** `BoHopNhatNguon.hop_nhat()` (`src/sec_genai/nap.py`).
- **Đầu vào cho:** `BoLamSach.xu_ly()` / `lam_sach()`.
- **Mức độ chi tiết (Grain):** Mỗi dòng là một quan sát XBRL thô của một doanh nghiệp; chưa khử trùng, có thể chứa giá trị thiếu, sai kiểu, sai đơn vị hoặc kỳ báo cáo không phải năm tài chính (`10-Q`).

| STT | Tên cột | Kiểu dữ liệu | Cho phép thiếu | Nguồn | Mô tả & ví dụ |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 1 | `cik` | `str` (10 chữ số) | Không | SEC / S&P 500 | Mã định danh doanh nghiệp SEC đã đệm số `0` ở đầu (VD: `0000789019`). |
| 2 | `symbol` | `str` | Không | S&P 500 / tên tệp | Mã chứng khoán doanh nghiệp; nếu không khớp S&P 500 sẽ lấy từ tên tệp (VD: `MSFT`, `NVDA`). |
| 3 | `ten_cong_ty` | `str` | Có | S&P 500 | Tên đầy đủ của doanh nghiệp (VD: `Microsoft Corp.`). |
| 4 | `gics_sector` | `str` | Có | S&P 500 | Nhóm ngành cấp 1 theo chuẩn GICS (VD: `Information Technology`). |
| 5 | `gics_sub_industry` | `str` | Có | S&P 500 | Phân ngành chi tiết theo chuẩn GICS (VD: `Systems Software`). |
| 6 | `nhom_nganh` | `str` | Có | `cau_hinh.yaml` | Nhóm ngành phân tích ánh xạ từ `gics_sub_industry` (xem Mục 4.2). |
| 7 | `tag` | `str` | Không | SEC Facts | Tên thẻ XBRL gốc thuộc nhánh `us-gaap` (VD: `Revenues`). |
| 8 | `unit` | `str` | Có | SEC Facts | Đơn vị đo gốc, chưa chuẩn hóa chữ hoa/thường hoặc khoảng trắng (VD: `USD`, `usd`). |
| 9 | `form` | `str` | Có | SEC Facts | Loại hồ sơ nộp lên SEC (VD: `10-K`, `10-Q`). |
| 10 | `fy` | `int` / `float` | Có | SEC Facts | Năm tài chính khai báo trên hồ sơ gốc. |
| 11 | `fp` | `str` | Có | SEC Facts | Kỳ báo cáo khai báo trên hồ sơ gốc (VD: `FY`, `Q1`). |
| 12 | `start` | `str` (`YYYY-MM-DD`) | Có | SEC Facts | Ngày bắt đầu kỳ kế toán; có thể thiếu hoặc sai định dạng. |
| 13 | `end` | `str` (`YYYY-MM-DD`) | Có | SEC Facts | Ngày kết thúc kỳ kế toán; có thể chứa ngày lỗi ngoài `[2017, 2026]` (VD: `2199-12-31`). |
| 14 | `filed` | `str` (`YYYY-MM-DD`) | Có | SEC Facts | Ngày nộp hồ sơ lên SEC. |
| 15 | `val` | `object` / `float` | Có | SEC Facts | Giá trị chỉ tiêu gốc; có thể chứa chuỗi lỗi kiểu (VD: `"khong_hop_le"`). |
| 16 | `so_ho_so_genai_nam` | `int` | Không (`>= 0`) | SEC EFTS | Số hồ sơ nhắc GenAI của doanh nghiệp trong năm ghép tương ứng (mặc định `0`). |
| 17 | `tong_ho_so_genai_23_26` | `int` | Không (`>= 0`) | SEC EFTS | Tổng số hồ sơ nhắc GenAI giai đoạn 2023–2026 của doanh nghiệp (mặc định `0`). |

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
