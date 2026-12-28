# Phân tích chuyển dịch cơ cấu đầu tư và mức độ hiện diện của Generative AI ở các doanh nghiệp S&P 500 giai đoạn 2018–2026

## Cau hoi phan tich

1. **Chuyển dịch cơ cấu đầu tư và hiệu quả tài chính (2018–2022 vs 2023–2026):** So với giai đoạn 2018–2022, trong giai đoạn 2023–2026 tỷ trọng chi tiêu vốn (`CapEx / Doanh thu`), chi phí nghiên cứu (`R&D / Doanh thu`) và biên lợi nhuận ròng (`Net Income / Doanh thu`) giữa **4 nhóm phân ngành GICS** (Bán dẫn & Thiết bị, Phần mềm & Dịch vụ IT, Nền tảng số & Phần cứng, Y tế & Công nghiệp (Đối chứng) — mỗi nhóm 11 doanh nghiệp) thay đổi bao nhiêu điểm phần trăm, và doanh nghiệp nào có mức dịch chuyển lớn nhất?
2. **Đối chiếu mức độ đề cập Generative AI với hành động đầu tư thực tế (2023–2026):** Mật độ hồ sơ SEC (`10-K`, `10-Q`, `8-K`) đề cập Generative AI (`"generative AI" OR "GenAI" OR "large language model"`) chênh lệch bao nhiêu lần giữa 4 nhóm phân ngành GICS, và hệ số tương quan (Pearson, Spearman) giữa số hồ sơ này với mức thay đổi tỷ trọng `CapEx / Doanh thu`, `R&D / Doanh thu` trên 44 doanh nghiệp là bao nhiêu?

## Nguon du lieu

| Nguồn | Đường dẫn | Giấy phép | Ghi chú |
| --- | --- | --- | --- |
| SEC EDGAR XBRL Company Facts API | `data/raw/facts/CIK*.json` ([Tài liệu API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)) | Public information (chính sách Website Dissemination của SEC; tự do sao chép/phân phối lại) | JSON lồng sâu, tải không cần API key (bắt buộc header `User-Agent`), `172,31 MiB` cho **44 doanh nghiệp** (44 tệp, lớn nhất `CSCO` `5,95 MiB`), tải về trong tháng 11/2026. |
| SEC EDGAR Full-Text Search (EFTS) API | `data/raw/efts/*.json` ([Cổng tìm kiếm EFTS](https://www.sec.gov/edgar/search/)) | Public information (chính sách Website Dissemination của SEC; tự do sao chép/phân phối lại) | REST API phân trang (`efts.sec.gov/LATEST/search-index`), lưu bộ đệm cục bộ `0,26 MiB` (44 tệp) vào `data/raw/efts/` để chạy offline. Đếm hồ sơ: 395 hit thô → khử trùng 33 dòng trùng theo `adsh` còn 362 hồ sơ duy nhất → lọc biểu mẫu (bỏ 1 hồ sơ `10-K/A`) và giai đoạn 2023–2026 (bỏ 4 hồ sơ năm 2022) còn **357 hồ sơ**. Truy vấn dùng `lte=2026-11-23` cho 28 doanh nghiệp và `lte=2026-11-25` cho 16 doanh nghiệp. |
| S&P 500 Companies GICS Constituents | `data/raw/sp500_constituents.csv` ([Kho nguồn](https://github.com/datasets/s-and-p-500-companies)) | CC BY-SA 4.0 (dẫn từ Wikipedia; ghi công và chia sẻ cùng giấy phép) | CSV 503 dòng, 8 cột (`Symbol`, `GICS Sector`, `GICS Sub-Industry`, `CIK`...), ghép với dữ liệu SEC qua khóa `CIK` (lọc 44 mã chia đều 4 nhóm × 11 DN). Ba cặp CIK trùng do cổ phiếu đa hạng: `GOOG`/`GOOGL`, `FOXA`/`FOX`, `NWSA`/`NWS` (chỉ Alphabet trong mẫu 44). |

Lưu ý giấy phép: quyền sao chép/phân phối lại dữ liệu SEC không bao gồm con dấu và biểu trưng của SEC hay nhãn hiệu EDGAR; `S&P 500®` là nhãn hiệu của S&P Dow Jones Indices LLC.

## Cach chay

Chạy từ thư mục gốc của kho mã trên PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Chạy từng giai đoạn riêng lẻ hoặc kiểm thử:

```powershell
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
pytest -q
```

Dữ liệu thô đã nằm sẵn trong kho Git tại `data/raw/` (`facts/` 44 tệp, `efts/` 44 tệp và `sp500_constituents.csv` — xem mục `Nguon du lieu` ở trên), clone kho về là chạy được ngay, không cần tải lại trước khi chạy. Nếu cần lấy lại từ nguồn, tải SEC EDGAR XBRL Company Facts và EFTS theo đường dẫn ở bảng `Nguon du lieu` (mục trên), còn danh mục S&P 500 từ `https://github.com/datasets/s-and-p-500-companies`, rồi đặt đúng đường dẫn khai báo trong `cau_hinh.yaml`. Xóa sạch `data/interim/`, `data/processed/`, `ket_qua/` rồi chạy lại lệnh `--giai-doan tat-ca` (không cần mạng) phải tái tạo đầy đủ đầu ra trong dưới 5 phút (lần chạy gần nhất: 16,07 giây, 28/12/2026 17:54:49–17:55:05 trong `ket_qua/nhat_ky.log`; `thoi_gian_chay_giay` = 16,07 trong `ket_qua/tom_tat.json`). Giai đoạn `bieu-do` đọc bảng sạch `data/processed/du_lieu_sach.csv` và dữ liệu EFTS `data/raw/efts/`; khi chạy `tat-ca`, EFTS được nạp một lần và dùng chung cho cả `nap` lẫn `bieu-do`.

Notebook EDA trước tiền xử lý: `notebooks/1.0-khao-sat-ban-dau.ipynb` là khảo sát dữ liệu ban đầu (EDA) thực hiện trước bước làm sạch — nó chỉ đọc `data/raw/` và `cau_hinh.yaml` (không đọc `data/interim/`, `data/processed/` hay `ket_qua/`), giữ nguyên bản ghi nguồn và chỉ dùng bảng đếm/cột tạm để kiểm tra chất lượng. Mở notebook bằng Jupyter hoặc VS Code (kernel Python 3) rồi chạy toàn bộ các ô tuần tự từ đầu.

Sau khi thêm hoặc cập nhật thư viện, ghim lại phiên bản chính xác:

```powershell
pip freeze > requirements.txt
```

Sản phẩm báo cáo (`tai_lieu/BAO_CAO.pdf`, 22 trang (12 trang thân bài)) và trình chiếu (`tai_lieu/SLIDE.pdf`, 10 trang) nằm trực tiếp trong `tai_lieu/` theo đúng cấu trúc kho bắt buộc.

## Cau truc thu muc

```text
GenAI_Analysis_SP500/
|-- README.md
|-- DUONG_DAN_KHO.txt
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- pyproject.toml           # khai bao pythonpath = ["src"] cho pytest
|-- .gitignore
|-- data/
|   |-- raw/                  # chi doc, co san cuc bo: facts/ (44 tep), efts/ (44 tep), sp500_constituents.csv
|   |-- external/
|   |-- interim/              # sinh ra tu ma (bang hop nhat tho)
|   `-- processed/            # sinh ra tu ma (bang sach cho phan tich)
|-- src/
|   `-- sec_genai/            # ma nguon chinh cua du an
|       |-- __init__.py       # xuat dung 6 ham cong khai vo mong
|       |-- cau_hinh.py       # lop CauHinh
|       |-- lop_co_so.py      # lop truu tuong BoNapDuLieu va he ngoai le
|       |-- nap.py            # NapSecFacts, NapSecEfts, NapSp500Csv, BoHopNhatNguon
|       |-- lam_sach.py       # BoLamSach
|       |-- phan_tich.py      # BoPhanTich
|       `-- bieu_do.py        # BoVeBieuDo
|-- tests/
|   |-- du_lieu_mau/          # tep mau nho (< 100 KB/tep)
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   |-- test_bieu_do.py
|   |-- test_chay.py
|   `-- test_cau_hinh.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                 # 4 bieu do png (>= 150 dpi)
|   |-- bang/                 # cac bang tong hop csv
|   |-- tom_tat.json          # tong hop so lieu chinh
|   `-- nhat_ky.log           # nhat ky chay bang logging
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

*(Trạng thái trên `main` (28/12/2026, 62 commit): đã cài đặt đầy đủ `CauHinh`, `lop_co_so.py`, `nap.py`, `lam_sach.py`, `phan_tich.py`, `bieu_do.py`, `__init__.py`, `chay.py`; 6 tệp kiểm thử `tests/test_nap.py`, `tests/test_lam_sach.py`, `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `tests/test_chay.py`, `tests/test_cau_hinh.py` (tổng 82 trường hợp kiểm thử từ 80 hàm test, 82 passed); cùng `notebooks/1.0-khao-sat-ban-dau.ipynb`, `tai_lieu/BAO_CAO.pdf`, `tai_lieu/SLIDE.pdf`, `tai_lieu/tu_dien_du_lieu.md`.)*

| Lớp | Tệp | Trách nhiệm |
| --- | --- | --- |
| `CauHinh` | `src/sec_genai/cau_hinh.py` | Đọc, kiểm tra tính hợp lệ và cung cấp đường dẫn, ngưỡng, danh sách cột, ánh xạ tag XBRL và `seed` từ `cau_hinh.yaml`. |
| `LoiDuAnError` *(và các lớp con `LoiCauHinhError`, `ThieuCotError`, `LoiDuLieuError`)* | `src/sec_genai/lop_co_so.py` | Định nghĩa hệ ngoại lệ riêng của chương trình để báo lỗi rõ tệp, cột và ngăn ngoại lệ thô tràn ra màn hình. |
| `BoNapDuLieu` *(ABC)* | `src/sec_genai/lop_co_so.py` | Quy định giao diện trừu tượng (`nap`) và kiểm tra tệp/cột dùng chung cho mọi bộ nạp nguồn dữ liệu. |
| `NapSecFacts` | `src/sec_genai/nap.py` | Kế thừa `BoNapDuLieu`, đọc và làm phẳng tệp JSON `companyfacts` (`us-gaap`) của SEC thành bảng giao dịch phẳng. |
| `NapSecEfts` | `src/sec_genai/nap.py` | Kế thừa `BoNapDuLieu`, đọc bộ đệm JSON kết quả tìm kiếm phân trang SEC EFTS và tổng hợp số hồ sơ đề cập Generative AI. |
| `NapSp500Csv` | `src/sec_genai/nap.py` | Kế thừa `BoNapDuLieu`, đọc bảng danh mục phân ngành GICS của S&P 500 từ tệp CSV. |
| `BoHopNhatNguon` | `src/sec_genai/nap.py` | Chứa `CauHinh` và các đối tượng `BoNapDuLieu` để nạp, đối chiếu khóa `cik` và hợp nhất (`merge`) các nguồn dữ liệu. |
| `BoLamSach` | `src/sec_genai/lam_sach.py` | Chứa `CauHinh` để xử lý không làm biến đổi đầu vào 4 nhóm khuyết tật dữ liệu XBRL/S&P 500 và ghi nhận thống kê làm sạch. |
| `BoPhanTich` | `src/sec_genai/phan_tich.py` | Chứa `CauHinh` để tính các chỉ số tài chính vector hóa bằng NumPy, tổng hợp theo nhóm GICS và tính hệ số tương quan. |
| `BoVeBieuDo` | `src/sec_genai/bieu_do.py` | Chứa `CauHinh` để dựng và xuất 4 biểu đồ `.png` (≥ 150 dpi) phục vụ trực tiếp hai câu hỏi phân tích. |

Ngoài các lớp công khai trên, `chay.py` còn có lớp riêng tư `_NapEftsDaTai` (bộ bọc bộ đệm EFTS đã tải) để dùng lại bảng EFTS đã nạp một lần cho cả giai đoạn `nap` lẫn `bieu-do` mà không đọc lại thư mục EFTS hay thay đổi API công khai của `sec_genai.nap`.

## Quyet dinh lam sach du lieu

*(Các số liệu trước làm sạch dưới đây đo trực tiếp từ dữ liệu thô `data/raw/` của **44 doanh nghiệp S&P 500** trên **681.518 dòng XBRL** từ năm 2017; sau làm sạch còn **1.425 dòng** trên **359 company-year** của **44 doanh nghiệp**, khớp `ket_qua/tom_tat.json`. Chuỗi kiểm chứng theo thứ tự mã chạy: 681.518 → 666.932 (ép kiểu/lọc ngày lỗi) → 23.552 (giữ `unit=usd` + ánh xạ 4 thẻ) → 4.326 (chỉ 10-K, kỳ 330–385 ngày, năm tài chính 2018–2026) → 1.425 (khử trùng).)*

Thống kê `thong_ke_lam_sach` của lần chạy cuối (`ket_qua/tom_tat.json`, `ket_qua/nhat_ky.log`): `gia_tri_thieu` 282785, `ban_ghi_trung` 2901, `kieu_sai` 14586, `danh_muc_chuan_hoa` 616272. Con số 317.252 ở bảng dưới là số dòng trùng đo trên dữ liệu thô theo khóa 5 cột `(cik, tag, unit, start, end)` trước khi lọc, còn 2901 là số dòng trùng bị loại ở bước khử trùng cuối trên khóa `(cik, chi_tieu, nam_tai_chinh)` sau khi các bước ép kiểu, chuẩn hóa đơn vị/tag, lọc biểu mẫu 10-K và kỳ báo cáo đã thu bảng xuống còn 4.326 dòng.

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| --- | --- | --- |
| **Giá trị thiếu**: Khuyết `start` (**282.785 dòng** thiếu ít nhất một trong `start`/`end`/`val` — chỉ tiêu thời điểm trên bảng cân đối kế toán), khuyết `fy`/`fp`; một số mã như `AMZN` không báo cáo tag R&D chuẩn US-GAAP (thiếu 8 năm 2018–2025; nhóm Nền tảng số còn 10 doanh nghiệp khi tính trung bình R&D). | Loại bỏ bản ghi thiếu `start` hoặc `end` khi tính chỉ tiêu lưu chuyển/kết quả kinh doanh theo kỳ; giữ `NaN` (không điền 0) cho R&D của `AMZN` và loại riêng khỏi mẫu tính trung bình R&D. | Chỉ tiêu kết quả kinh doanh (`Revenue`, `R&D`, `CapEx`, `Net Income`) bắt buộc có khoảng thời gian `[start, end]`; điền 0 cho `AMZN` sẽ làm méo trung bình ngành vì doanh nghiệp có chi R&D nhưng gộp vào khoản mục khác. |
| **Bản ghi trùng**: **317.252 dòng trùng (46,6%)** trên `(cik, tag, unit, start, end)` do báo cáo kỳ so sánh và bản đính chính `10-Q/A`; `3` `CIK` trùng trong `sp500_constituents.csv` do cổ phiếu đa hạng (`GOOG`/`GOOGL`, `FOXA`/`FOX`, `NWSA`/`NWS`). | Khử trùng `sp500_constituents.csv` theo `CIK` trước khi `merge`; với XBRL, lấy bản nộp đầu tiên (`filed` sớm nhất) cho mỗi `(cik, chỉ tiêu, năm tài chính)`, rồi ưu tiên tag theo thứ tự khai báo trong `cau_hinh.yaml` (tag đứng trước thắng). | Không khử trùng `CIK` trước khi `merge` sẽ nhân bản số dòng bảng kết quả; giữ báo cáo gốc (`filed` sớm nhất) tránh trộn số liệu gốc với số đã điều chỉnh (restated); thứ tự tag trong `cau_hinh.yaml` quyết định tag đồng nghĩa được ưu tiên. |
| **Kiểu dữ liệu sai & dị thường thời gian**: Khóa `CIK` ở CSV là `int64` còn ở SEC JSON là chuỗi 10 ký tự đệm `0`; cột ngày dạng chuỗi; tồn tại ngày lỗi `1900-01-01` → `2199-12-31` ở hồ sơ `ORCL`; kỳ `10-Q` trộn lẫn 3 tháng và cộng dồn YTD; năm tài chính 53 tuần (`JNJ` kết thúc `2021-01-03`). | Chuẩn hóa `cik` về chuỗi 10 ký tự (`zfill(10)`); ép kiểu `datetime`/`float64`; loại bản ghi có `end` ngoài miền hợp lệ (`2017–2026`); chỉ giữ kỳ báo cáo năm `10-K` có độ dài `330–385` ngày và gán năm tài chính theo ngày giữa kỳ `(start + (end - start)/2).year`. | Tránh lệch khóa ghép, loại ngày lỗi hệ thống, tránh cộng đúp kỳ YTD và xử lý triệt để va chạm năm tài chính 53 tuần. |
| **Danh mục chưa chuẩn hóa**: Doanh nghiệp dùng/đổi nhiều tag XBRL cho cùng 1 chỉ tiêu (VD: `Revenues` vs `RevenueFromContractWithCustomerExcludingAssessedTax`; `ResearchAndDevelopmentExpense` vs `ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost`); `unit` lệch chữ hoa/thường (3 cặp như `segment` vs `Segment`). | Ánh xạ danh sách tag đồng nghĩa về 4 chỉ tiêu chuẩn (`revenue`, `rd`, `capex`, `net_income`) theo bảng quy tắc trong `cau_hinh.yaml`; chuẩn hóa `unit` về chữ thường và lọc đúng `usd` cho chỉ tiêu tiền tệ. | Không chuẩn hóa sẽ làm mất chuỗi thời gian của nhiều công ty khi họ đổi chuẩn kế toán (ASC 606) hoặc dùng tag đặc thù phần mềm như `ADBE`. |

**Phạm vi độ phủ của đợt tải dữ liệu tháng 11/2026 (44 doanh nghiệp, 359 company-year):**

- 2018–2025: đủ 44/44 doanh nghiệp mỗi năm; cộng 7 doanh nghiệp năm 2026 thành 359 company-year.
- 2026: chỉ 7/44 doanh nghiệp đã có `10-K` đủ kỳ (`AAPL`, `ADI`, `BDX`, `CSCO`, `INTU`, `MU`, `QCOM` — niên độ kết thúc 7–10/2026); 23 doanh nghiệp niên độ kết thúc 31/12 sẽ nộp trong 2–4/2027.
- `NVDA` thiếu `capex` 2018–2020: nguồn facts chỉ có `PaymentsToAcquirePropertyPlantAndEquipment` cho kỳ đủ năm 2010–2012 (theo năm giữa kỳ), còn `PaymentsToAcquireProductiveAssets` bắt đầu từ kỳ 2021 (niên độ 2021-02-01 đến 2022-01-30, ghi nhận năm tài chính 2021 theo ngày giữa kỳ) và có đủ cho 2021–2025. Đây là giới hạn của nguồn, không sửa được bằng cấu hình.
- `AMZN` thiếu `rd` 2018–2025 (8 năm) như nêu ở bảng trên; phép tính trung bình R&D loại riêng `AMZN` (nhóm Nền tảng số còn 10 doanh nghiệp).
- Do 2026 chỉ có 7/44 doanh nghiệp (phân bố không đều giữa các nhóm), các chỉ số của giai đoạn `2023-2026` không so sánh ngang được với `2018-2022` (đủ 44 doanh nghiệp/năm). Đã thực hiện độ nhạy bỏ năm 2026 (2023–2025 đủ 44 doanh nghiệp): ΔCapEx bình quân 1,917→2,028; Δbiên 1,566→1,025; ΔR&D −0,009→+0,054 (đổi dấu) điểm phần trăm — xem khối `do_ben_vung` trong `ket_qua/tom_tat.json`.

## Ket qua chinh

- **Câu hỏi 1 — Chuyển dịch cơ cấu đầu tư & biên lợi nhuận (2023–2026 vs 2018–2022):** Ngành tăng `CapEx` mạnh nhất là `Phần mềm & Dịch vụ IT` (**+3,41 đpt**, sau đó `Bán dẫn & Thiết bị` **+3,24 đpt**; `Nền tảng số & Phần cứng` **+0,74 đpt**; `Y tế & Công nghiệp (Đối chứng)` **+0,28 đpt**). Trung bình 44 doanh nghiệp: ΔCapEx **+1,92 đpt**, ΔR&D **−0,01 đpt**, Δbiên LN **+1,57 đpt** (làm tròn hai chữ số; giá trị đầy đủ trong `tom_tat.json`). Trung vị: ΔCapEx **+0,111**, ΔR&D **+0,178**, Δbiên **+2,245** đpt — bình quân ΔCapEx dương ở cả 4 nhóm nhưng trung vị âm ở 2/4 nhóm công nghệ (Nền tảng số −0,224; Phần mềm −0,612); chỉ **24/44** doanh nghiệp tăng CapEx; ORCL+MSFT chiếm **58,5%** tổng chênh lệch, bỏ 2 doanh nghiệp này bình quân chỉ **+0,834** (phần mềm bỏ ORCL còn +0,162). Trung vị Δbiên dương ở 3/4 nhóm (+2,339; +2,152; +3,769; −1,224). Dịch chuyển lớn nhất theo doanh nghiệp: `ORCL` CapEx **+35,88 đpt**; `PLTR` R&D **−20,76 đpt** và biên LN **+87,74 đpt**. Độ nhạy bỏ 2026: ΔCapEx 1,917→**2,028**, Δbiên 1,566→**1,025**, ΔR&D −0,009→**+0,054** (đổi dấu).
- **Câu hỏi 2 — Đối chiếu đề cập Generative AI và hành động đầu tư (2023–2026):** Tổng **357 hồ sơ** GenAI 2023–2026; `IBM` nhắc nhiều nhất (38 hồ sơ). Cao nhất `Phần mềm & Dịch vụ IT` **187 hồ sơ** (TB 17,0, trung vị 14 hồ sơ/DN), thấp nhất `Y tế & Công nghiệp (Đối chứng)` **13 hồ sơ** (TB 1,18, trung vị 1 hồ sơ/DN), tỉ số **14,38 lần** theo bình quân (khoảng 14,0 theo trung vị 3/7/14/1 cho bốn nhóm). **9/44 doanh nghiệp không có hồ sơ** (4 bán dẫn, 4 đối chứng, 1 nền tảng); 5 doanh nghiệp đầu chiếm 35,3%, 10 doanh nghiệp đầu chiếm 59,4% tổng hồ sơ. Tương quan với ΔCapEx: Pearson **−0,084**, Spearman **−0,313** (44 DN); với ΔR&D: Pearson **−0,190**, Spearman **−0,081** (43 DN, thiếu `AMZN`). Độ nhạy: bỏ ORCL còn −0,149/−0,344; bỏ ORCL+TXN còn −0,075/−0,305; trong nhóm Pearson đổi dấu (Nền tảng +0,868, Phần mềm −0,376, Bán dẫn −0,358, Đối chứng −0,108); nhóm 0 hồ sơ có trung vị ΔCapEx **+1,015** so với **−0,253** ở nhóm có hồ sơ. Kết luận: số hồ sơ chưa cho thấy quan hệ tuyến tính ổn định với thay đổi đầu tư (mức nhắc cao nhất của nhóm phần mềm là mô tả mức nhắc, không phải bằng chứng đầu tư).

Biểu đồ:
- `ket_qua/hinh/h1_capex_rd_theo_nganh.png`
- `ket_qua/hinh/h2_bien_loi_nhuan_tang_truong.png`
- `ket_qua/hinh/h3_ho_so_genai_theo_nam.png`
- `ket_qua/hinh/h4_tuong_quan_genai_dau_tu.png`

Bảng:
- `ket_qua/bang/b1_tong_hop_theo_nganh_gics.csv`
- `ket_qua/bang/b2_thay_doi_theo_doanh_nghiep.csv`

## Moi truong

- Python 3.12.8 *(đã kiểm chứng trên `.venv`)*
- Windows 11 (10.0.26200)
- Cài đặt: `pip install -r requirements.txt`
