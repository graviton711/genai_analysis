# Phân tích chuyển dịch cơ cấu đầu tư và mức độ hiện diện của Generative AI ở các doanh nghiệp S&P 500 giai đoạn 2018–2026

## Cau hoi phan tich

1. **Chuyển dịch cơ cấu đầu tư và hiệu quả tài chính (2018–2022 vs 2023–2026):** So với giai đoạn 2018–2022, trong giai đoạn 2023–2026 tỷ trọng chi tiêu vốn (`CapEx / Doanh thu`), chi phí nghiên cứu (`R&D / Doanh thu`) và biên lợi nhuận ròng (`Net Income / Doanh thu`) giữa **4 nhóm phân ngành GICS** (Bán dẫn & Thiết bị, Phần mềm & Dịch vụ IT, Nền tảng số & Phần cứng, Y tế & Công nghiệp (Đối chứng) — mỗi nhóm 11 doanh nghiệp) thay đổi bao nhiêu điểm phần trăm, và doanh nghiệp nào có mức dịch chuyển lớn nhất?
2. **Đối chiếu mức độ đề cập Generative AI với hành động đầu tư thực tế (2023–2026):** Mật độ hồ sơ SEC (`10-K`, `10-Q`, `8-K`) đề cập Generative AI (`"generative AI" OR "GenAI" OR "large language model"`) chênh lệch bao nhiêu lần giữa 4 nhóm phân ngành GICS, và hệ số tương quan (Pearson, Spearman) giữa số hồ sơ này với mức thay đổi tỷ trọng `CapEx / Doanh thu`, `R&D / Doanh thu` trên 44 doanh nghiệp là bao nhiêu?

## Nguon du lieu

| Nguồn | Đường dẫn | Giấy phép | Ghi chú |
| --- | --- | --- | --- |
| SEC EDGAR XBRL Company Facts API | `data/raw/facts/CIK*.json` ([Tài liệu API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)) | Public Domain (US Government) | JSON lồng sâu, tải không cần API key (bắt buộc header `User-Agent`), `172,31 MB` cho **44 doanh nghiệp** (44 tệp, lớn nhất `CSCO` `5,95 MB`), cập nhật tới 11/2026. |
| SEC EDGAR Full-Text Search (EFTS) API | `data/raw/efts/*.json` ([Cổng tìm kiếm EFTS](https://www.sec.gov/edgar/search/)) | Public Domain (US Government) | REST API phân trang (`efts.sec.gov/LATEST/search-index`), lưu bộ đệm cục bộ `0,26 MB` (44 tệp) vào `data/raw/efts/` để chạy offline. |
| S&P 500 Companies GICS Constituents | `data/raw/sp500_constituents.csv` ([Kho nguồn](https://github.com/datasets/s-and-p-500-companies)) | ODC-PDDL / Public Domain | CSV 503 dòng, 8 cột (`Symbol`, `GICS Sector`, `GICS Sub-Industry`, `CIK`...), ghép với dữ liệu SEC qua khóa `CIK` (lọc 44 mã chia đều 4 nhóm × 11 DN). |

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

Dữ liệu thô đã có sẵn trong kho mã tại `data/raw/` và được Git theo dõi (`facts/` 44 tệp, `efts/` 44 tệp và `sp500_constituents.csv`), không cần tải lại trước khi chạy. Xóa sạch `data/interim/`, `data/processed/`, `ket_qua/` rồi chạy lại lệnh `--giai-doan tat-ca` (không cần mạng) phải tái tạo đầy đủ đầu ra trong dưới 5 phút. Giai đoạn `bieu-do` đọc bảng sạch `data/processed/du_lieu_sach.csv` và dữ liệu EFTS `data/raw/efts/`; khi chạy `tat-ca`, EFTS được nạp một lần và dùng chung cho cả `nap` lẫn `bieu-do`.

Notebook EDA trước tiền xử lý: `notebooks/1.0-khao-sat-ban-dau.ipynb` là khảo sát dữ liệu ban đầu (EDA) thực hiện trước bước làm sạch — nó chỉ đọc `data/raw/` và `cau_hinh.yaml` (không đọc `data/interim/`, `data/processed/` hay `ket_qua/`), giữ nguyên bản ghi nguồn và chỉ dùng bảng đếm/cột tạm để kiểm tra chất lượng. Mở notebook bằng Jupyter hoặc VS Code (kernel Python 3) rồi chạy toàn bộ các ô tuần tự từ đầu.

Sau khi thêm hoặc cập nhật thư viện, ghim lại phiên bản chính xác:

```powershell
pip freeze > requirements.txt
```

## Cau truc thu muc

```text
GenAI_Analysis_SP500/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- pyproject.toml           # khai bao pythonpath = ["src"] cho pytest
|-- .gitignore
|-- data/
|   |-- raw/                  # chi doc, da theo doi trong Git: facts/ (44 tep), efts/ (44 tep), sp500_constituents.csv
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
|   `-- test_chay.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                 # 4 bieu do png (>= 150 dpi)
|   |-- bang/                 # cac bang tong hop csv
|   |-- tom_tat.json          # tong hop so lieu chinh
|   `-- nhat_ky.log           # nhat ky chay bang logging
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- bao_cao_latex/       # mã nguồn báo cáo LaTeX (XeLaTeX)
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

*(Trạng thái trên `main` (28/12/2026): đã cài đặt đầy đủ `CauHinh`, `lop_co_so.py`, `nap.py`, `lam_sach.py`, `phan_tich.py`, `bieu_do.py`, `__init__.py`, `chay.py`; 5 tệp kiểm thử `tests/test_nap.py`, `tests/test_lam_sach.py`, `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `tests/test_chay.py` (tổng 59 test); cùng `notebooks/1.0-khao-sat-ban-dau.ipynb`, `tai_lieu/BAO_CAO.pdf`, `tai_lieu/bao_cao_latex/`, `tai_lieu/tu_dien_du_lieu.md`.)*

## Báo cáo LaTeX

Nguồn báo cáo nằm ở `tai_lieu/bao_cao_latex/` (XeLaTeX, TeX Gyre Termes, A4; 13 trang gồm bìa, mục lục và 11 trang thân bài). Biên dịch cục bộ bằng Tectonic hoặc XeLaTeX:

```powershell
cd tai_lieu\bao_cao_latex
tectonic -X compile main.tex
# hoặc: xelatex main.tex (chạy 2 lần để cập nhật mục lục)
```

Khi đưa lên Overleaf, tải cả thư mục dưới dạng `.zip`, đặt **Menu → Compiler → XeLaTeX** (mặc định pdfLaTeX sẽ lỗi `fontspec`), tệp chính `main.tex`. Bản PDF sau khi biên dịch được chép đè lên `tai_lieu/BAO_CAO.pdf`.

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

## Quyet dinh lam sach du lieu

*(Các số liệu trước làm sạch dưới đây đo trực tiếp từ dữ liệu thô `data/raw/` của **44 doanh nghiệp S&P 500** trên **681.518 dòng XBRL** từ năm 2017; sau làm sạch còn **1.425 dòng** trên **359 company-year** của **44 doanh nghiệp**, khớp `ket_qua/tom_tat.json`.)*

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| --- | --- | --- |
| **Giá trị thiếu**: Khuyết `start` (**282.785 dòng** — chỉ tiêu thời điểm trên bảng cân đối kế toán), khuyết `fy`/`fp`; một số mã như `AMZN` không báo cáo tag R&D chuẩn US-GAAP (thiếu 8 năm 2018–2025; nhóm Nền tảng số còn 10 doanh nghiệp khi tính trung bình R&D). | Loại bỏ bản ghi thiếu `start` hoặc `end` khi tính chỉ tiêu lưu chuyển/kết quả kinh doanh theo kỳ; giữ `NaN` (không điền 0) cho R&D của `AMZN` và loại riêng khỏi mẫu tính trung bình R&D. | Chỉ tiêu kết quả kinh doanh (`Revenue`, `R&D`, `CapEx`, `Net Income`) bắt buộc có khoảng thời gian `[start, end]`; điền 0 cho `AMZN` sẽ làm méo trung bình ngành vì doanh nghiệp có chi R&D nhưng gộp vào khoản mục khác. |
| **Bản ghi trùng**: **317.252 dòng trùng (46,6%)** trên `(cik, tag, unit, start, end)` do báo cáo kỳ so sánh và bản đính chính `10-Q/A`; `3` `CIK` trùng trong `sp500_constituents.csv` do cổ phiếu đa hạng (`GOOG`/`GOOGL`...). | Khử trùng `sp500_constituents.csv` theo `CIK` trước khi `merge`; với XBRL, lấy bản nộp đầu tiên (`filed` sớm nhất) cho mỗi `(cik, chỉ tiêu, năm tài chính)`, rồi ưu tiên tag theo thứ tự khai báo trong `cau_hinh.yaml` (tag đứng trước thắng). | Không khử trùng `CIK` trước khi `merge` sẽ nhân bản số dòng bảng kết quả; giữ báo cáo gốc (`filed` sớm nhất) tránh trộn số liệu gốc với số đã điều chỉnh (restated); thứ tự tag trong `cau_hinh.yaml` quyết định tag đồng nghĩa được ưu tiên. |
| **Kiểu dữ liệu sai & dị thường thời gian**: Khóa `CIK` ở CSV là `int64` còn ở SEC JSON là chuỗi 10 ký tự đệm `0`; cột ngày dạng chuỗi; tồn tại ngày lỗi `1900-01-01` → `2199-12-31` ở hồ sơ `ORCL`; kỳ `10-Q` trộn lẫn 3 tháng và cộng dồn YTD; năm tài chính 53 tuần (`JNJ` kết thúc `2021-01-03`). | Chuẩn hóa `cik` về chuỗi 10 ký tự (`zfill(10)`); ép kiểu `datetime`/`float64`; loại bản ghi có `end` ngoài miền hợp lệ (`2017–2026`); chỉ giữ kỳ báo cáo năm `10-K` có độ dài `330–385` ngày và gán năm tài chính theo ngày giữa kỳ `(start + (end - start)/2).year`. | Tránh lệch khóa ghép, loại ngày lỗi hệ thống, tránh cộng đúp kỳ YTD và xử lý triệt để va chạm năm tài chính 53 tuần. |
| **Danh mục chưa chuẩn hóa**: Doanh nghiệp dùng/đổi nhiều tag XBRL cho cùng 1 chỉ tiêu (VD: `Revenues` vs `RevenueFromContractWithCustomerExcludingAssessedTax`; `ResearchAndDevelopmentExpense` vs `ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost`); `unit` lệch chữ hoa/thường (3 cặp như `segment` vs `Segment`). | Ánh xạ danh sách tag đồng nghĩa về 4 chỉ tiêu chuẩn (`revenue`, `rd`, `capex`, `net_income`) theo bảng quy tắc trong `cau_hinh.yaml`; chuẩn hóa `unit` về chữ thường và lọc đúng `usd` cho chỉ tiêu tiền tệ. | Không chuẩn hóa sẽ làm mất chuỗi thời gian của nhiều công ty khi họ đổi chuẩn kế toán (ASC 606) hoặc dùng tag đặc thù phần mềm như `ADBE`. |

**Phạm vi độ phủ của snapshot chốt ngày 24/11/2026 (44 doanh nghiệp, 359 company-year):**

- 2018–2025: đủ 44/44 doanh nghiệp mỗi năm; cộng 7 doanh nghiệp năm 2026 thành 359 company-year.
- 2026: chỉ 7/44 doanh nghiệp đã có `10-K` đủ kỳ (`AAPL`, `ADI`, `BDX`, `CSCO`, `INTU`, `MU`, `QCOM` — niên độ kết thúc 7–11/2026); 23 doanh nghiệp niên độ kết thúc 31/12 sẽ nộp trong 2–4/2027.
- `NVDA` thiếu `capex` 2018–2020: nguồn facts chỉ có `PaymentsToAcquirePropertyPlantAndEquipment` cho kỳ đủ năm 2010–2012 (theo năm giữa kỳ), còn `PaymentsToAcquireProductiveAssets` bắt đầu từ kỳ 2021 (niên độ 2021-02-01 đến 2022-01-30, ghi nhận năm tài chính 2021 theo ngày giữa kỳ) và có đủ cho 2021–2025. Đây là giới hạn của nguồn, không sửa được bằng cấu hình.
- `AMZN` thiếu `rd` 2018–2025 (8 năm) như nêu ở bảng trên; phép tính trung bình R&D loại riêng `AMZN` (nhóm Nền tảng số còn 10 doanh nghiệp).
- Do 2026 chỉ có 7/44 doanh nghiệp (phân bố không đều giữa các nhóm), các chỉ số của giai đoạn `2023-2026` không so sánh ngang được với `2018-2022` (đủ 44 doanh nghiệp/năm); báo cáo cần ghi rõ phạm vi này và nên bổ sung so sánh 2023–2025 trên đủ 44 doanh nghiệp.

## Ket qua chinh

- **Câu hỏi 1 — Chuyển dịch cơ cấu đầu tư & biên lợi nhuận (2023–2026 vs 2018–2022):** Ngành tăng `CapEx` mạnh nhất là `Phần mềm & Dịch vụ IT` (**+3,41 đpt**, sau đó `Bán dẫn & Thiết bị` **+3,24 đpt**; `Nền tảng số & Phần cứng` **+0,74 đpt**; `Y tế & Công nghiệp (Đối chứng)` **+0,28 đpt**). Trung bình 44 doanh nghiệp: ΔCapEx **+1,92 đpt**, ΔR&D **−0,01 đpt**, Δbiên LN **+1,57 đpt**. Dịch chuyển lớn nhất theo doanh nghiệp: `ORCL` CapEx **+35,88 đpt**; `PLTR` R&D **−20,76 đpt** và biên LN **+87,74 đpt**.
- **Câu hỏi 2 — Đối chiếu đề cập Generative AI và hành động đầu tư (2023–2026):** Tổng **357 hồ sơ** GenAI 2023–2026; `IBM` nhắc nhiều nhất. Cao nhất `Phần mềm & Dịch vụ IT` **187 hồ sơ** (TB 17,0 hồ sơ/DN), thấp nhất `Y tế & Công nghiệp (Đối chứng)` **13 hồ sơ** (TB 1,18 hồ sơ/DN), tỉ số **14,38 lần**. Tương quan với ΔCapEx: Pearson **−0,084**, Spearman **−0,313** (44 DN); với ΔR&D: Pearson **−0,190**, Spearman **−0,081** (43 DN, thiếu `AMZN`).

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
