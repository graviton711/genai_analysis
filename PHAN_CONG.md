# Phân công công việc — Nhóm 29

## 1. Bảng phân công

*(Số commit sẽ cập nhật khớp `git shortlog -sn` trước hạn nộp; mỗi thành viên cần tối thiểu 10 commit rải đều trên nhánh riêng theo mục 5.8 đề bài.)*

| MSSV | Họ tên | Các mô-đun và lớp phụ trách | Số commit |
| --- | --- | --- | --- |
| 25280041 | Phan Đặng Thái Sơn | `cau_hinh.yaml`, `cau_hinh.py` (`CauHinh`), `lop_co_so.py` (`BoNapDuLieu`, hệ `LoiDuAnError`), `nap.py` (`NapSecFacts`, `NapSecEfts`, `NapSp500Csv`, `BoHopNhatNguon`, `nap_du_lieu`), `__init__.py`, `chay.py`, `tests/test_nap.py` | 0 *(cập nhật theo git log)* |
| 25280021 | Trần Đăng Khoa | `lam_sach.py` (`BoLamSach`, `lam_sach`, `thong_ke_lam_sach`), `tests/test_lam_sach.py`, `tai_lieu/tu_dien_du_lieu.md` | 0 *(cập nhật theo git log)* |
| 25280097 | Vũ Tuấn Đạt | `phan_tich.py` (`BoPhanTich`, `tong_hop`, `tra_loi_cau_hoi`), `bieu_do.py` (`BoVeBieuDo`, `ve_bieu_do`), `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `notebooks/1.0-khao-sat-ban-dau.ipynb` | 0 *(cập nhật theo git log)* |

---

## 2. Giải thích thuật ngữ tài chính & công thức dùng chung

### 2.1 Thuật ngữ nguồn dữ liệu SEC & S&P 500

- **SEC EDGAR:** Hệ thống công bố báo cáo tài chính bắt buộc của Ủy ban Chứng khoán Mỹ (SEC). Mọi công ty niêm yết tại Mỹ đều phải nộp báo cáo lên đây.
- **CIK (Central Index Key):** Mã định danh duy nhất gồm 10 chữ số do SEC cấp cho từng công ty (ví dụ NVIDIA là `0001045810`). Khác với mã cổ phiếu (`symbol`) có thể bị đổi hoặc có nhiều hạng cổ phiếu (như `GOOG` và `GOOGL` cùng thuộc Alphabet), `CIK` không đổi nên dùng làm khóa chính để ghép bảng.
- **XBRL & Tag (`us-gaap`):** Chuẩn gắn thẻ dữ liệu số trong báo cáo tài chính Mỹ. Mỗi khoản mục (như Doanh thu, Chi phí R&D) được gán một tên thẻ (`tag`). Vấn đề thực tế là các công ty khác nhau (hoặc cùng một công ty qua các năm) có thể dùng các tên thẻ khác nhau cho cùng một khoản mục.
- **Các loại biểu mẫu (`form`):**
  - `10-K`: Báo cáo tài chính **thường niên (cả năm)** đã kiểm toán. Đây là nguồn chính để lấy số liệu tài chính theo năm vì đầy đủ cả 4 chỉ tiêu.
  - `10-Q`: Báo cáo tài chính **theo quý** (chưa kiểm toán). Thường chứa cả số liệu 3 tháng và số liệu cộng dồn từ đầu năm (**YTD** — 6 tháng, 9 tháng), không có quý 4 riêng.
  - `10-Q/A`, `10-K/A`: Bản **nộp sửa đổi / đính chính** của báo cáo trước đó.
  - `8-K`: Báo cáo **sự kiện bất thường** (ra mắt sản phẩm lớn, hợp tác AI, thay đổi chiến lược...).
- **Kỳ báo cáo so sánh (Comparative periods):** Khi nộp `10-K` năm 2025, công ty luôn in lại số liệu năm 2024 và 2023 để đối chiếu. Vì vậy cùng một năm của một công ty xuất hiện lặp nhiều lần trong tệp JSON với các ngày nộp (`filed`) khác nhau — phải chọn bản có ngày `filed` mới nhất.
- **Năm tài chính 53 tuần:** Một số công ty Mỹ kết thúc năm tài chính vào Chủ nhật cuối năm thay vì đúng ngày 31/12 (ví dụ FY2020 của Johnson & Johnson chạy từ `2019-12-30` đến `2021-01-03`). Nếu lấy năm theo ngày kết thúc (`2021`) sẽ bị trùng đè lên FY2021. Cách xử lý chuẩn là lấy năm của **ngày giữa kỳ**:
  - `nam_tai_chinh = (start + (end - start) / 2).year`
- **GICS (Global Industry Classification Standard):** Hệ thống phân loại ngành chuẩn toàn cầu gồm 2 cấp dùng trong đồ án: ngành lớn (`GICS Sector`, ví dụ *Information Technology*, *Health Care*) và phân ngành chi tiết (`GICS Sub-Industry`, ví dụ *Semiconductors*, *Application Software*).

### 2.2 Chỉ tiêu tài chính & công thức tính

- **Doanh thu (`revenue`, đơn vị: USD):** Tổng số tiền bán hàng hóa và cung cấp dịch vụ trong năm tài chính.
- **Chi tiêu vốn — CapEx (`capex`, đơn vị: USD):** Khoản tiền chi mua sắm, xây dựng tài sản cố định dài hạn (trung tâm dữ liệu AI, máy chủ GPU, nhà máy sản xuất chip, nhà xưởng).
- **Chi phí Nghiên cứu & Phát triển — R&D (`rd`, đơn vị: USD):** Khoản tiền chi cho nghiên cứu công nghệ, phát triển phần mềm/mô hình/sản phẩm mới.
  - *Lưu ý dữ liệu:* Amazon (`AMZN`) không tách mục R&D chuẩn GAAP mà gộp vào *Technology & Infrastructure*, nên để `NaN` (không điền `0`) để tránh kéo lệch trung bình ngành.
- **Lợi nhuận ròng (`net_income`, đơn vị: USD):** Lợi nhuận cuối cùng sau khi đã trừ mọi chi phí hoạt động, R&D, lãi vay và thuế.
- **Tỷ trọng CapEx trên Doanh thu (`capex_pct`, đơn vị: `%`):**
  - `capex_pct = (capex / revenue) * 100`
  - Cho biết công ty trích bao nhiêu phần trăm doanh thu để đầu tư hạ tầng/tài sản cố định.
- **Tỷ trọng R&D trên Doanh thu (`rd_pct`, đơn vị: `%`):**
  - `rd_pct = (rd / revenue) * 100`
  - Cho biết cường độ chi cho nghiên cứu phát triển so với quy mô doanh thu.
- **Biên lợi nhuận ròng (`bien_ln_pct`, đơn vị: `%`):**
  - `bien_ln_pct = (net_income / revenue) * 100`
  - Cho biết trên 100 USD doanh thu, công ty giữ lại được bao nhiêu USD lãi ròng.
- **Tốc độ tăng trưởng doanh thu theo năm (`tang_truong_dt_pct`, đơn vị: `%`):**
  - `tang_truong_dt_pct(t) = ((revenue(t) - revenue(t-1)) / revenue(t-1)) * 100`
- **Mức thay đổi giữa 2 giai đoạn (`delta_*`, đơn vị: điểm phần trăm — `đpt`):**
  - `delta_X = mean(X giai đoạn 2023–2026) - mean(X giai đoạn 2018–2022)`
  - *Phân biệt `%` và `điểm phần trăm (đpt)`:* Khi tỷ lệ tăng từ `10%` lên `15%`, mức chênh lệch là **`+5 đpt`** (không gọi là tăng 5%).
- **Mật độ hồ sơ đề cập Generative AI (`so_ho_so_genai`, đơn vị: hồ sơ):**
  - Số lượng hồ sơ `10-K`, `10-Q`, `8-K` nộp trong giai đoạn `2023–2026` có chứa `"generative AI"`, `"GenAI"` hoặc `"large language model"` (lấy từ `data/raw/efts/`).
- **Hệ số tương quan (`Pearson` và `Spearman`, miền `[-1, 1]`):**
  - **Pearson (`r`):** Đo mức độ liên hệ tuyến tính giữa `so_ho_so_genai` và `delta_capex_pct` (hoặc `delta_rd_pct`). Dễ bị ảnh hưởng bởi giá trị ngoại lai lớn.
  - **Spearman (`rho`):** Đo mức độ đồng biến theo **thứ hạng**, ít nhạy với ngoại lai. Tính trực tiếp bằng `s1.rank().corr(s2.rank())` (không cần cài `scipy`).

---

## 3. Luồng dữ liệu giữa 3 thành viên (Hợp đồng cột)

Cả 3 thành viên làm trên các tệp tách biệt và nối với nhau bằng 2 bảng trung gian:

- **Đầu ra của Sơn (`nap_du_lieu`) → Đầu vào của Khoa (`lam_sach`):**
  - Một `pd.DataFrame` đã ghép ngang 3 nguồn (`facts` + `sp500_constituents.csv` + tổng hợp `efts`), gồm các cột bắt buộc:
  - `cik`, `symbol`, `ten_cong_ty`, `gics_sector`, `gics_sub_industry`, `tag`, `unit`, `form`, `fy`, `fp`, `start`, `end`, `filed`, `val`, `so_ho_so_genai_nam`
- **Đầu ra của Khoa (`lam_sach`) → Đầu vào của Đạt (`tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`):**
  - Một `pd.DataFrame` sạch, mỗi dòng là một cặp `(cik, chi_tieu, nam_tai_chinh)` đã lọc kỳ `10-K` (`330–385` ngày), khử trùng theo ngày `filed` mới nhất và chuẩn hóa 4 chỉ tiêu (`revenue`, `rd`, `capex`, `net_income`), gồm các cột:
  - `cik`, `symbol`, `ten_cong_ty`, `gics_sector`, `gics_sub_industry`, `chi_tieu`, `nam_tai_chinh`, `val`, `so_ho_so_genai_nam`, `giai_doan` (`"2018-2022"` hoặc `"2023-2026"`)

---

## 4. Chi tiết công việc từng thành viên

### 4.1 Phan Đặng Thái Sơn (`25280041`) — Lõi kiến trúc, nạp dữ liệu & điều phối CLI

*(Đảm nhận thiết kế khung OOP, chuẩn hóa khóa ghép 3 nguồn JSON/CSV và điểm vào chạy toàn bộ chương trình.)*

#### Tệp 1: `cau_hinh.yaml`
- Lưu toàn bộ đường dẫn tương đối (`data/raw/facts`, `data/raw/efts`, `data/raw/sp500_constituents.csv`, `data/interim/`, `data/processed/`, `ket_qua/`).
- Lưu các tham số có thể chỉnh mà không sửa code:
  - `seed: 20262`
  - `nam_bat_dau: 2018`, `nam_ket_thuc: 2026`, `nam_chia_giai_doan: 2023`
  - `so_ngay_ky_nam_min: 330`, `so_ngay_ky_nam_max: 385`
  - `anh_xa_tag`: danh sách tag ưu tiên cho 4 chỉ tiêu (`revenue`, `rd`, `capex`, `net_income`) — nhớ đưa đủ tag phần mềm `ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost` (cho `ADBE`, `TTWO`) và `PaymentsToAcquireProductiveAssets` (cho `NVDA`).
  - `cot_bat_buoc`: danh sách cột bắt buộc ở từng khâu.

#### Tệp 2: `src/sec_genai/lop_co_so.py`
- **Hệ ngoại lệ tự định nghĩa:**
  - `LoiDuAnError(Exception)`: ngoại lệ gốc của dự án.
  - `LoiCauHinhError(LoiDuAnError)`: lỗi đọc hoặc thiếu khóa trong `cau_hinh.yaml`.
  - `ThieuCotError(LoiDuAnError)`: lỗi thiếu cột bắt buộc trong `DataFrame`.
  - `LoiDuLieuError(LoiDuAnError)`: lỗi bảng rỗng, tệp không tồn tại, hoặc cột toàn giá trị thiếu.
- **Lớp trừu tượng `BoNapDuLieu(abc.ABC)`:**
  - `@abstractmethod def nap(self, duong_dan: Path) -> pd.DataFrame`: mọi lớp con phải cài đè.
  - `kiem_tra_duong_dan(self, duong_dan: Path) -> None`: báo `LoiDuLieuError` nếu không tồn tại.
  - `kiem_tra_cot(self, df: pd.DataFrame, cot_can: list[str], ten_nguon: str) -> None`: báo `ThieuCotError` nếu thiếu cột.
  - `__repr__(self) -> str`: trả mô tả ngắn tên lớp để ghi nhật ký/debug.

#### Tệp 3: `src/sec_genai/cau_hinh.py`
- **Lớp `CauHinh`:**
  - `__init__(self, du_lieu: dict)`: kiểm tra đủ các mục bắt buộc trong cấu hình, thiếu thì phát `LoiCauHinhError`.
  - `@classmethod def tu_yaml(cls, duong_dan: str | Path) -> "CauHinh"`: đọc tệp YAML bằng `yaml.safe_load`.
  - `@property`: `duong_dan_tho`, `anh_xa_tag`, `seed`, `pham_vi_nam`.
  - Phương thức đặc biệt: `__getitem__(self, khoa: str)` (truy cập nhanh `ch["seed"]`) và `__repr__`.

#### Tệp 4: `src/sec_genai/nap.py`
- **Lớp `NapSecFacts(BoNapDuLieu)`:**
  - Cài đè `nap(duong_dan: Path) -> pd.DataFrame`: đọc 1 tệp JSON hoặc tất cả `*.json` trong thư mục `data/raw/facts/`, duyệt phần `facts -> us-gaap`, làm phẳng ra bảng cột `cik, symbol, tag, unit, form, fy, fp, start, end, filed, val`.
  - `@staticmethod def chuan_hoa_cik(cik: int | str) -> str`: đổi mọi dạng `CIK` thành chuỗi đúng 10 chữ số đệm `0` ở đầu (`str(int(cik)).zfill(10)`).
- **Lớp `NapSecEfts(BoNapDuLieu)`:**
  - Cài đè `nap(duong_dan: Path) -> pd.DataFrame`: đọc offline các tệp JSON đã tải sẵn trong `data/raw/efts/`, trích xuất `cik`, `form`, `file_date`, tính `nam_nop`, rồi đếm `so_ho_so_genai_nam` theo `(cik, nam_nop)`.
- **Lớp `NapSp500Csv(BoNapDuLieu)`:**
  - Cài đè `nap(duong_dan: Path) -> pd.DataFrame`: đọc `sp500_constituents.csv`, chuẩn hóa cột `cik` bằng `NapSecFacts.chuan_hoa_cik`, đổi tên cột sang không dấu (`symbol`, `ten_cong_ty`, `gics_sector`, `gics_sub_industry`).
- **Lớp `BoHopNhatNguon` *(quan hệ chứa)*:**
  - `__init__(self, cau_hinh: CauHinh, nap_facts: BoNapDuLieu, nap_efts: BoNapDuLieu, nap_sp500: BoNapDuLieu)`: nhận các đối tượng bộ nạp qua tham số.
  - `hop_nhat(self, thu_muc_tho: Path) -> pd.DataFrame`: gọi `.nap()` của cả 3 bộ nạp; khử trùng `CIK` ở bảng S&P 500 trước khi `merge`; ghép bảng `facts` với S&P 500 theo `cik` và ghép số liệu EFTS theo `(cik, nam)` (điền `0` nếu năm đó không có hồ sơ nhắc AI); ghi log số dòng trước/sau và số khóa không khớp.
- **Hàm vỏ mỏng công khai:**
  - `nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame`: không ghi tệp. Nếu `duong_dan` là thư mục (như `data/raw/`) thì gọi `BoHopNhatNguon`; nếu là 1 tệp `.csv`/`.json` lẻ (dùng cho test) thì gọi lớp con tương ứng.

#### Tệp 5: `src/sec_genai/__init__.py` & `chay.py`
- `__init__.py`: xuất đúng 6 hàm công khai trong `__all__` (`nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`, `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`).
- `chay.py`:
  - Dùng `argparse` nhận `--giai-doan` (`nap`, `lam-sach`, `phan-tich`, `bieu-do`, `tat-ca`) và `--cau-hinh` (mặc định `cau_hinh.yaml`).
  - Khởi tạo `logging` ghi vào `ket_qua/nhat_ky.log`; xong mỗi giai đoạn in đúng 1 dòng `[xong] <giai-doan>`.
  - Giai đoạn `nap` lưu `data/interim/hop_nhat_tho.csv` (hoặc `.parquet`), `lam-sach` lưu `data/processed/du_lieu_sach.csv`, `phan-tich` lưu `ket_qua/bang/*.csv` và `ket_qua/tom_tat.json` (đúng schema mục 5.4), `bieu-do` lưu `ket_qua/hinh/*.png`.
  - Bắt `LoiDuAnError` và mọi lỗi hệ thống → in thông báo gọn nêu rõ tệp/cột lỗi rồi `sys.exit(1)` (tuyệt đối không để traceback tràn ra màn hình).

#### Tệp 6: `tests/test_nap.py` & `tests/du_lieu_mau/`
- Tạo bộ dữ liệu mẫu nhỏ (< 100 KB/tệp) trong `tests/du_lieu_mau/` mô phỏng đúng cấu trúc 3 nguồn.
- Viết ít nhất 3 test: `test_nap_du_lieu_thuong`, `test_nap_du_lieu_khong_ton_tai`, `test_nap_du_lieu_thieu_cot`.

---

### 4.2 Trần Đăng Khoa (`25280021`) — Làm sạch dữ liệu XBRL & Từ điển dữ liệu

*(Đảm nhận toàn bộ logic xử lý 4 nhóm khuyết tật dữ liệu thực tế và kiểm chứng tính bất biến của số liệu làm sạch.)*

#### Tệp 1: `src/sec_genai/lam_sach.py`
- **Lớp `BoLamSach` *(quan hệ chứa — nhận `CauHinh` qua `__init__`)*:**
  - `xu_ly(self, df: pd.DataFrame) -> pd.DataFrame`:
    - Bước 1 — Kiểm tra đầu vào: nếu `df.empty` phát `LoiDuLieuError`; thiếu cột bắt buộc phát `ThieuCotError`; nếu cột giá trị cốt lõi (`val`, `end`, `tag`) toàn `NaN` phát `LoiDuLieuError`. Luôn làm việc trên `df.copy()` để **không làm đổi `df` gốc**.
    - Bước 2 — Xử lý kiểu dữ liệu & ngày dị thường (`kieu_sai`): ép `start`, `end`, `filed` sang `datetime` (`errors="coerce"`); ép `val` sang số; loại bỏ bản ghi có ngày lỗi ngoài miền `[2017, 2026]` (ví dụ mốc `2199-12-31` của `ORCL`).
    - Bước 3 — Chuẩn hóa danh mục (`danh_muc_chuan_hoa`): đưa cột `unit` về chữ thường và chỉ giữ `usd`; ánh xạ cột `tag` về 4 tên chuẩn (`revenue`, `rd`, `capex`, `net_income`) theo `cau_hinh.anh_xa_tag` kèm độ ưu tiên tag.
    - Bước 4 — Xử lý giá trị thiếu & lọc kỳ báo cáo (`gia_tri_thieu`): loại bỏ dòng thiếu `start`, `end` hoặc `val`; chỉ giữ báo cáo năm `form == "10-K"` có độ dài `(end - start).days` trong `[330, 385]`; tính `nam_tai_chinh` bằng ngày giữa kỳ `(start + (end - start) / 2).year`; lọc `nam_tai_chinh` trong `[2018, 2026]` và gán cột `giai_doan` (`"2018-2022"` hoặc `"2023-2026"`).
    - Bước 5 — Khử bản ghi trùng (`ban_ghi_trung`): sắp xếp theo độ ưu tiên tag tăng dần và `filed` giảm dần, gọi `drop_duplicates(subset=["cik", "chi_tieu", "nam_tai_chinh"], keep="first")`.
  - `@property def bao_cao_gan_nhat(self) -> dict[str, int]`: trả thống kê số ô/dòng xử lý của lần chạy gần nhất.
  - Phương thức đặc biệt: `__len__(self) -> int` (trả số bước/quy tắc làm sạch đang áp dụng) và `__repr__`.
  - **Bất biến quan trọng:** Gọi `lam_sach(df)` hai lần trên cùng 1 `df` phải ra 2 bảng giống hệt nhau; không ghi bất kỳ tệp nào ra ổ đĩa.
- **Hai hàm vỏ mỏng công khai:**
  - `lam_sach(df: pd.DataFrame) -> pd.DataFrame`
  - `thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]`: trả về từ điển có **đúng 4 khóa**: `"gia_tri_thieu"`, `"ban_ghi_trung"`, `"kieu_sai"`, `"danh_muc_chuan_hoa"` (mỗi giá trị là `int`).

#### Tệp 2: `tests/test_lam_sach.py`
- Phải phủ đủ **3 ca biên bắt buộc** (dùng `pytest.raises` kiểm tra đúng lớp ngoại lệ):
  - `test_lam_sach_bang_rong` → phát `LoiDuLieuError`
  - `test_lam_sach_thieu_cot` → phát `ThieuCotError`
  - `test_lam_sach_cot_toan_thieu` → phát `LoiDuLieuError`
- Kiểm thử thường & bất biến:
  - `test_lam_sach_khong_sua_dau_vao`: kiểm tra `df` trước và sau khi gọi `lam_sach(df)` không bị biến đổi; gọi 2 lần ra kết quả bằng nhau.
  - `test_lam_sach_nam_53_tuan_va_ngay_loi`: kiểm tra ngày `2199-12-31` bị loại và kỳ `2019-12-30` → `2021-01-03` được gán đúng năm `2020`.
  - `test_thong_ke_lam_sach_bat_bien` *(kiểm thử bất biến bắt buộc)*: tạo bảng nhỏ 6–8 dòng tự biết trước đáp số tính tay cho cả 4 khóa (`gia_tri_thieu`, `ban_ghi_trung`, `kieu_sai`, `danh_muc_chuan_hoa`) và khẳng định kết quả khớp chính xác từng số nguyên.

#### Tệp 3: `tai_lieu/tu_dien_du_lieu.md`
- Ghi rõ bảng mô tả từng cột (đầu vào thô và đầu ra sạch): tên cột, nguồn dữ liệu, kiểu dữ liệu, đơn vị đo (`USD`, `%`, `hồ sơ`, `ngày`), miền giá trị hợp lệ, và ghi chú ngoại lệ (như `AMZN` thiếu tag R&D chuẩn GAAP).

---

### 4.3 Vũ Tuấn Đạt (`25280097`) — Phân tích định lượng & Trực quan hóa

*(Đảm nhận tính toán chỉ số tài chính bằng NumPy/pandas, trả lời 2 câu hỏi bằng số liệu và dựng 4 biểu đồ đạt chuẩn trình bày.)*

#### Tệp 1: `src/sec_genai/phan_tich.py`
- **Lớp `BoPhanTich` *(quan hệ chứa — nhận `CauHinh` qua `__init__`)*:**
  - `tinh_chi_so_nam(self, df: pd.DataFrame) -> pd.DataFrame`: xoay bảng (`pivot_table`) về dạng 1 dòng / `(cik, symbol, nam_tai_chinh)` có đủ 4 cột `revenue`, `rd`, `capex`, `net_income` kèm `gics_sector`, `gics_sub_industry`, `so_ho_so_genai_nam`, `giai_doan`. Tính vector hóa bằng NumPy (`np.where` tránh chia cho 0): `capex_pct`, `rd_pct`, `bien_ln_pct`, `tang_truong_dt_pct`.
  - `tinh_thay_doi_doanh_nghiep(self, df_nam: pd.DataFrame) -> pd.DataFrame`: tính trung bình từng chỉ số theo 2 giai đoạn `2018-2022` và `2023-2026` cho từng doanh nghiệp, suy ra `delta_capex_pct`, `delta_rd_pct`, `delta_bien_ln_pct` (đơn vị: `đpt`) và tổng `tong_ho_so_genai_23_26`.
  - `tong_hop_theo(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame`: kiểm tra mọi cột trong `theo` có tồn tại không (thiếu thì phát `ThieuCotError`), tính trung bình, trung vị, độ lệch chuẩn theo các cột nhóm.
  - `tra_loi(self, df: pd.DataFrame) -> dict[str, object]`: tính toàn bộ con số trả lời 2 câu hỏi (gồm hệ số tương quan Pearson và Spearman dùng `rank().corr()`), trả về từ điển các số/chuỗi thuần (không trả kiểu `np.float64` để xuất JSON không lỗi).
  - `@property def moc_chia_giai_doan(self) -> tuple[int, int]` và cài đè `__repr__`, `__eq__`.
- **Hai hàm vỏ mỏng công khai:**
  - `tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame`
  - `tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]`

#### Tệp 2: `src/sec_genai/bieu_do.py`
- **Lớp `BoVeBieuDo` *(quan hệ chứa — nhận `CauHinh` qua `__init__`)*:**
  - Dựng và lưu 4 tệp `.png` (độ phân giải ≥ 150 dpi, có tiêu đề, nhãn trục + đơn vị, chú giải, không cắt trục gây hiểu nhầm, không dùng `plt.show()`, luôn `plt.close(fig)` sau khi lưu):
    - `h1_capex_rd_theo_nganh.png`: Biểu đồ cột nhóm so sánh `CapEx/Doanh thu (%)` và `R&D/Doanh thu (%)` giữa `2018–2022` và `2023–2026` theo `GICS Sector` / nhóm phân ngành.
    - `h2_bien_loi_nhuan_tang_truong.png`: Biểu đồ thanh ngang xếp hạng mức thay đổi biên lợi nhuận ròng (`đpt`) và `CapEx/Doanh thu (đpt)` của các doanh nghiệp tiêu biểu, tô màu theo ngành GICS.
    - `h3_ho_so_genai_theo_nam.png`: Biểu đồ đường chuỗi thời gian tổng số hồ sơ SEC nhắc Generative AI từ `2018` đến `2026` chia theo nhóm ngành GICS (đánh dấu mốc bùng nổ 2023).
    - `h4_tuong_quan_genai_dau_tu.png`: Biểu đồ phân tán (scatter) giữa `tong_ho_so_genai_23_26` (trục X) và `delta_capex_pct` (trục Y, đơn vị `đpt`), tô màu theo nhóm GICS và gắn nhãn mã doanh nghiệp nổi bật (`ORCL`, `MSFT`, `NVDA`, `IBM`, `META`, `INTC`).
  - Phương thức đặc biệt: `__repr__`.
- **Hàm vỏ mỏng công khai:**
  - `ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]`: chỉ ghi ảnh vào `thu_muc_ra` và trả về danh sách đường dẫn `Path` của 4 ảnh đã lưu.

#### Tệp 3: `tests/test_phan_tich.py`, `tests/test_bieu_do.py` & `notebooks/1.0-khao-sat-ban-dau.ipynb`
- `test_phan_tich.py` (≥ 4 test): `test_tong_hop_thuong`, `test_tong_hop_thieu_cot` (`pytest.raises(ThieuCotError)`), `test_tra_loi_cau_hoi_thuong`, `test_tra_loi_cau_hoi_bang_rong` (`pytest.raises(LoiDuLieuError)`).
- `test_bieu_do.py` (≥ 2 test): `test_ve_bieu_do_tao_du_tep_png` (dùng `tmp_path`, kiểm tra đủ 4 ảnh tồn tại và `stat().st_size > 0`), `test_ve_bieu_do_bang_rong` (`pytest.raises(LoiDuLieuError)`).
- `1.0-khao-sat-ban-dau.ipynb`: Khảo sát nhanh 3 nguồn trong `data/raw/` (số dòng, tỷ lệ thiếu, tỷ lệ trùng, các tag XBRL khác nhau) để làm tư liệu viết báo cáo.

---

## 5. Quy ước làm việc nhóm & Git

- **Trình tự ghép nối:** Sơn chốt trước `cau_hinh.yaml`, `lop_co_so.py` và dữ liệu mẫu `tests/du_lieu_mau/` rồi đẩy lên nhánh chính để Khoa và Đạt kéo về code song song không phải chờ nhau.
- **Nhánh Git:** Mỗi người làm trên nhánh riêng (`feat/nap-du-lieu`, `feat/lam-sach`, `feat/phan-tich-bieu-do`), gộp về `main` qua Pull Request hoặc merge có thông điệp rõ ràng.
- **Tài khoản Git:** Mỗi thành viên cài cố định 1 cặp `git config user.name` và `user.email` khớp họ tên/email trường để lịch sử `git shortlog -sn` khớp bảng mục 1.
- **Chuẩn mã nguồn:** Mọi lớp, phương thức công khai và 6 hàm trong `__init__.py` đều có chú thích kiểu (`type hints`) và docstring theo khuôn mục 5.6 của đề bài (`Tham so`, `Tra ve`, `Ngoai le`).
- **Thư viện:** Cài `pandas`, `numpy`, `pyyaml`, `matplotlib`, `pytest` trong `.venv` rồi ghim phiên bản bằng `pip freeze > requirements.txt` (xóa các gói không dùng tới trước khi nộp).
