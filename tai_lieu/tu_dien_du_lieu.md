# Từ điển dữ liệu (`sec_genai`)

Tài liệu này mô tả cấu trúc dữ liệu trước và sau bước làm sạch trong pipeline `sec_genai`, các bảng ánh xạ chuẩn hóa từ `cau_hinh.yaml` và quy tắc xử lý 4 nhóm khuyết tật dữ liệu SEC XBRL.

## Giấy phép nguồn

Dữ liệu SEC EDGAR (Company Facts, EFTS) là *public information* theo chính sách Website Dissemination của SEC: thông tin trên `sec.gov` được tự do sao chép và phân phối lại, trừ con dấu/biểu trưng của SEC và nhãn hiệu EDGAR. Danh mục S&P 500 trong `data/raw/sp500_constituents.csv` (bộ dữ liệu `datasets/s-and-p-500-companies`, dẫn từ Wikipedia) dùng giấy phép CC BY-SA 4.0 — bắt buộc ghi công và chia sẻ các bản phái sinh cùng giấy phép; `S&P 500®` là nhãn hiệu của S&P Dow Jones Indices LLC.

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

## 3. Bảng dữ liệu sau làm sạch (`cot_sach` — 12 cột)

- **Tạo bởi:** `BoLamSach.xu_ly()` / `lam_sach()` (`src/sec_genai/lam_sach.py`).
- **Khóa chính (Grain):** Duy nhất theo bộ 3 cột **`(cik, chi_tieu, nam_tai_chinh)`**.
- **Quy ước đơn vị:** Toàn bộ giá trị `val` trong bảng sạch đã được lọc giữ duy nhất đơn vị chuẩn `usd` (cột `unit` được lược bỏ sau bước lọc).

| STT | Tên cột | Kiểu dữ liệu | Cho phép thiếu | Miền giá trị / Quy ước | Mô tả |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 1 | `cik` *(PK)* | `str` | Không | Đúng 10 chữ số | Mã định danh doanh nghiệp SEC. |
| 2 | `symbol` | `str` | Không | Chuỗi không rỗng | Mã chứng khoán doanh nghiệp. |
| 3 | `ten_cong_ty` | `str` | Có | Chuỗi | Tên đầy đủ của doanh nghiệp. |
| 4 | `gics_sector` | `str` | Có | Chuỗi | Nhóm ngành cấp 1 GICS. |
| 5 | `gics_sub_industry` | `str` | Có | Chuỗi | Phân ngành chi tiết GICS. |
| 6 | `nhom_nganh` | `str` | Có | 4 nhóm ngành (Mục 4.2) | Nhóm ngành phân tích. |
| 7 | `chi_tieu` *(PK)* | `str` | Không | `revenue`, `rd`, `capex`, `net_income` | Chỉ tiêu tài chính chuẩn hóa từ thẻ XBRL (`tag`). |
| 8 | `nam_tai_chinh` *(PK)* | `int` | Không | `2018..2026` | Năm tài chính tính theo năm của ngày giữa kỳ `start + (end - start) / 2`. |
| 9 | `val` | `float` | Không | Số thực hợp lệ (đơn vị `usd`) | Giá trị chỉ tiêu tài chính đã ép kiểu số. |
| 10 | `so_ho_so_genai_nam` | `int` | Không | `>= 0` | Số hồ sơ GenAI trong năm tương ứng. |
| 11 | `tong_ho_so_genai_23_26` | `int` | Không | `>= 0` | Tổng số hồ sơ GenAI giai đoạn 2023–2026. |
| 12 | `giai_doan` | `str` | Không | `2018-2022`, `2023-2026` | Phân giai đoạn trước (`<= 2022`) và trong làn sóng GenAI (`>= 2023`). |

---

## 4. Bảng ánh xạ chuẩn hóa (`cau_hinh.yaml`)

### 4.1. Ánh xạ thẻ XBRL sang chỉ tiêu (`anh_xa_tag`)
Thứ tự liệt kê từ trên xuống là **thứ tự ưu tiên giảm dần** dùng ở bước khử trùng:

| Chỉ tiêu chuẩn (`chi_tieu`) | Danh sách thẻ XBRL `us-gaap` (theo thứ tự ưu tiên) |
| :--- | :--- |
| `revenue` | 1. `Revenues`<br>2. `RevenueFromContractWithCustomerExcludingAssessedTax`<br>3. `SalesRevenueNet`<br>4. `RevenueFromContractWithCustomerIncludingAssessedTax`<br>5. `SalesRevenueGoodsNet`<br>6. `SalesRevenueServicesNet` |
| `rd` | 1. `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost`<br>2. `ResearchAndDevelopmentExpense`<br>3. `ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost` |
| `capex` | 1. `PaymentsToAcquirePropertyPlantAndEquipment`<br>2. `PaymentsToAcquireProductiveAssets`<br>3. `PaymentsToAcquireOtherProductiveAssets` |
| `net_income` | 1. `NetIncomeLoss`<br>2. `ProfitLoss`<br>3. `NetIncomeLossAvailableToCommonStockholdersBasic` |

### 4.2. Ánh xạ phân ngành GICS sang nhóm ngành (`anh_xa_nhom_nganh`)

| Nhóm ngành (`nhom_nganh`) | Các phân ngành `gics_sub_industry` thuộc nhóm |
| :--- | :--- |
| **Bán dẫn & Thiết bị** | `Semiconductors`, `Semiconductor Materials & Equipment` |
| **Phần mềm & Dịch vụ IT** | `Systems Software`, `Application Software`, `IT Consulting & Other Services` |
| **Nền tảng số & Phần cứng** | `Technology Hardware, Storage & Peripherals`, `Communications Equipment`, `Interactive Media & Services`, `Broadline Retail`, `Interactive Home Entertainment`, `Movies & Entertainment` |
| **Y tế & Công nghiệp (Đối chứng)** | `Pharmaceuticals`, `Health Care Equipment`, `Biotechnology`, `Construction Machinery & Heavy Transportation Equipment`, `Agricultural & Farm Machinery`, `Industrial Conglomerates` |

---

## 5. Quy trình 5 bước làm sạch & thống kê 4 nhóm khuyết tật XBRL

Hàm `BoLamSach.xu_ly()` chạy tuần tự 5 bước trên bản sao `df.copy()` (không làm thay đổi bảng gốc):

1. **Kiểm tra đầu vào:** Báo `LoiDuLieuError` nếu bảng rỗng hoặc cột `val` toàn giá trị thiếu; báo `ThieuCotError` nếu thiếu cột bất kỳ trong `cot_hop_nhat`.
2. **Ép kiểu & lọc ngày lỗi:** Ép `val` sang số và `start`, `end`, `filed` sang ngày (`errors="coerce"`); loại bỏ dòng có năm của `start` hoặc `end` ngoài khoảng `[2017, 2026]` (như `2199-12-31`).
3. **Chuẩn hóa danh mục & ánh xạ chỉ tiêu:** Chuẩn hóa `unit` bằng `strip().lower()`, lọc giữ `usd`; bỏ khoảng trắng ở `tag`, ánh xạ về 4 chỉ tiêu chuẩn kèm thứ hạng ưu tiên và loại thẻ không hợp lệ.
4. **Lọc kỳ báo cáo & gán thời gian:** Loại dòng thiếu `start`/`end`/`val`, lọc `form == "10-K"`, giữ kỳ dài `330..385` ngày (bao phủ **năm tài chính 53 tuần**, VD: JNJ `2019-12-30` → `2021-01-03` dài `370` ngày được gán `nam_tai_chinh = 2020`). Lọc `nam_tai_chinh` trong `[2018, 2026]` và gán `giai_doan` theo mốc `[2022, 2023]`.
5. **Khử trùng bản ghi:** Sắp xếp theo `(cik, chi_tieu, nam_tai_chinh)` tăng dần, ưu tiên `filed` sớm nhất (`NaT` xếp cuối), sau đó ưu tiên `tag` có thứ hạng cao nhất trong `anh_xa_tag`, giữ lại bản ghi đầu tiên.

### Chỉ số thống kê trả về bởi `BoLamSach.bao_cao_gan_nhat` & `thong_ke_lam_sach(truoc, sau)`

| Khóa thống kê (`int`) | Nhóm khuyết tật XBRL | Thời điểm & cách đếm | Kết quả trên `mau_hop_nhat_tho.csv` |
| :--- | :--- | :--- | :---: |
| `gia_tri_thieu` | Giá trị thiếu (`NA`/`NaN`) | Đếm trên bảng đầu vào số dòng thiếu ít nhất 1 trong 3 cột `start`, `end`, `val`. | `2` |
| `kieu_sai` | Sai kiểu dữ liệu & ngày lỗi | Đếm ở Bước 2 số dòng có `val` hoặc `start`/`end`/`filed` khác rỗng nhưng ép kiểu lỗi, hoặc `start`/`end` ngoài `[2017, 2026]`. | `2` |
| `danh_muc_chuan_hoa` | Đơn vị chưa chuẩn hóa | Đếm ở Bước 3 số dòng có `unit` gốc khác với dạng chuẩn `strip().lower()`. | `18` |
| `ban_ghi_trung` | Bản ghi trùng lặp theo kỳ | Đếm ở Bước 5 số dòng bị loại khi khử trùng theo `(cik, chi_tieu, nam_tai_chinh)`. | `2` |

*Kiểm chứng trên `tests/du_lieu_mau/mau_hop_nhat_tho.csv`: bảng sạch trả về đúng `12` dòng × `12` cột, giữ năm 53 tuần của `JNJ` (`2020`, `2018-2022`), loại các dòng sai kiểu/ngày lỗi của `ORCL`, và khử trùng đúng theo `filed` sớm nhất (`NVDA 2023` = `60000`) cũng như độ ưu tiên `tag` (`MSFT 2023` = `245122`).*
