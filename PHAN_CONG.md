# Phân công công việc — Nhóm 29

## 1. Bảng phân công

*(Cập nhật cột số commit khớp `git shortlog -sn` trước khi nộp; mỗi thành viên ≥ 10 commit rải đều trên nhánh riêng.)*

| MSSV | Họ tên | Các mô-đun và lớp phụ trách | Số commit |
| --- | --- | --- | --- |
| 25280041 | Phan Đặng Thái Sơn | `cau_hinh.yaml`, `cau_hinh.py` (`CauHinh`), `lop_co_so.py` (`BoNapDuLieu`, `LoiDuAnError`), `nap.py` (`NapSecFacts`, `NapSecEfts`, `NapSp500Csv`, `BoHopNhatNguon`, `nap_du_lieu`), `__init__.py`, `chay.py`, `tests/test_nap.py` | 0 |
| 25280021 | Trần Đăng Khoa | `lam_sach.py` (`BoLamSach`, `lam_sach`, `thong_ke_lam_sach`), `tests/test_lam_sach.py`, `tai_lieu/tu_dien_du_lieu.md` | 0 |
| 25280097 | Vũ Tuấn Đạt | `phan_tich.py` (`BoPhanTich`, `tong_hop`, `tra_loi_cau_hoi`), `bieu_do.py` (`BoVeBieuDo`, `ve_bieu_do`), `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `notebooks/1.0-khao-sat-ban-dau.ipynb` | 0 |

## 2. Luồng xử lý toàn hệ thống

```mermaid
flowchart TD
    TOP["chay.py + CauHinh (cau_hinh.yaml) - dieu phoi 4 giai doan, ghi ket_qua/nhat_ky.log"]

    subgraph RAW["data/raw/ (chi doc)"]
        R1["facts/*.json"]
        R2["efts/*.json"]
        R3["sp500_constituents.csv"]
    end

    subgraph S1["1. nap.py - Thai Son (ke thua BoNapDuLieu ABC)"]
        N1["NapSecFacts"]
        N2["NapSecEfts"]
        N3["NapSp500Csv"]
        M["BoHopNhatNguon -> nap_du_lieu()"]
        N1 & N2 & N3 --> M
    end

    TOP -.-> S1
    R1 --> N1
    R2 --> N2
    R3 --> N3

    M --> INT["data/interim/hop_nhat_tho.csv"]
    INT --> S2["2. lam_sach.py - Dang Khoa: BoLamSach -> lam_sach() & thong_ke_lam_sach()"]
    S2 --> PROC["data/processed/du_lieu_sach.csv"]

    PROC --> S3["3. phan_tich.py - Tuan Dat: BoPhanTich -> tong_hop() & tra_loi_cau_hoi()"]
    PROC --> S4["4. bieu_do.py - Tuan Dat: BoVeBieuDo -> ve_bieu_do()"]

    S3 --> O1["ket_qua/bang/*.csv & tom_tat.json"]
    S4 --> O2["ket_qua/hinh/h1..h4.png"]
```

## 3. Hợp đồng cột dữ liệu giữa các khâu

Ba thành viên code song song dựa trên 2 lược đồ cột cố định sau:

```text
[Sơn: nap_du_lieu()] -> [Khoa: lam_sach()]
  cik, symbol, ten_cong_ty, gics_sector, gics_sub_industry,
  tag, unit, form, fy, fp, start, end, filed, val, so_ho_so_genai_nam

[Khoa: lam_sach()] -> [Đạt: tong_hop() / tra_loi_cau_hoi() / ve_bieu_do()]
  cik, symbol, ten_cong_ty, gics_sector, gics_sub_industry,
  chi_tieu, nam_tai_chinh, val, so_ho_so_genai_nam, giai_doan
```

## 4. Khung lớp và hàm cần code theo từng thành viên

### 4.1 Phan Đặng Thái Sơn (`25280041`)

Phụ trách cấu hình, hệ ngoại lệ, lớp trừu tượng nạp dữ liệu, hợp nhất 3 nguồn và điểm vào `chay.py`.

```python
# src/sec_genai/lop_co_so.py
class LoiDuAnError(Exception): ...
class LoiCauHinhError(LoiDuAnError): ...
class ThieuCotError(LoiDuAnError): ...
class LoiDuLieuError(LoiDuAnError): ...

class BoNapDuLieu(ABC):
    @abstractmethod
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...
    def kiem_tra_duong_dan(self, duong_dan: Path) -> None: ...
    def kiem_tra_cot(self, df: pd.DataFrame, cot_can: list[str], ten_nguon: str) -> None: ...
    def __repr__(self) -> str: ...

# src/sec_genai/cau_hinh.py
class CauHinh:
    @classmethod
    def tu_yaml(cls, duong_dan: str | Path) -> "CauHinh": ...
    @property
    def anh_xa_tag(self) -> dict[str, list[str]]: ...
    @property
    def seed(self) -> int: ...
    def __getitem__(self, khoa: str) -> object: ...
    def __repr__(self) -> str: ...

# src/sec_genai/nap.py
class NapSecFacts(BoNapDuLieu):
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...       # lam phang us-gaap tu JSON
    @staticmethod
    def chuan_hoa_cik(cik: int | str) -> str: ...             # dem 0 thanh 10 ky tu

class NapSecEfts(BoNapDuLieu):
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...       # dem so_ho_so_genai theo (cik, nam)

class NapSp500Csv(BoNapDuLieu):
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...       # doc CSV GICS, chuan hoa CIK

class BoHopNhatNguon:                                         # quan he chua (composition)
    def __init__(self, cau_hinh: CauHinh, nap_facts: BoNapDuLieu,
                 nap_efts: BoNapDuLieu, nap_sp500: BoNapDuLieu) -> None: ...
    def hop_nhat(self, thu_muc_tho: Path) -> pd.DataFrame: ... # khu trung CIK S&P 500 roi merge

def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame: ...   # vo mong, khong ghi tep
```

Ngoài ra cần hoàn thiện `cau_hinh.yaml` (đường dẫn tương đối, `seed`, ngưỡng ngày `330–385`, bảng ánh xạ tag gồm cả `ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost` và `PaymentsToAcquireProductiveAssets`), `src/sec_genai/__init__.py` (xuất đúng 6 hàm công khai), `chay.py` (`argparse` 5 giai đoạn, `logging`, xuất `ket_qua/tom_tat.json`, bắt `LoiDuAnError` trả mã thoát khác 0), `tests/du_lieu_mau/` (< 100 KB/tệp) và `tests/test_nap.py` (≥ 3 test).

### 4.2 Trần Đăng Khoa (`25280021`)

Phụ trách làm sạch 4 nhóm khuyết tật XBRL, thống kê trước/sau và viết `tai_lieu/tu_dien_du_lieu.md`.

```python
# src/sec_genai/lam_sach.py
class BoLamSach:                                              # quan he chua: nhan CauHinh
    def __init__(self, cau_hinh: CauHinh) -> None: ...
    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame: ...    # lam viec tren df.copy(), idempotent
    @property
    def bao_cao_gan_nhat(self) -> dict[str, int]: ...
    def __len__(self) -> int: ...                             # so quy tac lam sach dang ap dung
    def __repr__(self) -> str: ...

def lam_sach(df: pd.DataFrame) -> pd.DataFrame: ...           # vo mong, khong ghi tep, khong sua df
def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]: ...
# Tra ve dung 4 khoa: gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa
```

Thứ tự xử lý trong `BoLamSach.xu_ly`: (1) kiểm tra bảng rỗng / thiếu cột / cột giá trị toàn thiếu; (2) ép kiểu ngày & số, loại ngày lỗi ngoài `[2017, 2026]` như `2199-12-31`; (3) chuẩn hóa `unit` về chữ thường (`usd`) và ánh xạ tag XBRL về 4 tên chuẩn (`revenue`, `rd`, `capex`, `net_income`); (4) loại thiếu `start/end/val`, lọc `form == "10-K"` dài `330–385` ngày, gán `nam_tai_chinh` theo ngày giữa kỳ và chia `giai_doan` (`2018-2022`, `2023-2026`); (5) khử trùng theo `(cik, chi_tieu, nam_tai_chinh)` giữ ưu tiên tag cao nhất và `filed` mới nhất.

Trong `tests/test_lam_sach.py` viết tối thiểu 6 test: đủ 3 ca biên bắt buộc (`test_lam_sach_bang_rong`, `test_lam_sach_thieu_cot`, `test_lam_sach_cot_toan_thieu` dùng `pytest.raises`), kiểm tra bất biến đầu vào, xử lý năm 53 tuần / ngày `2199-12-31`, và **kiểm thử bất biến** so sánh `thong_ke_lam_sach` với đáp số tính tay.

### 4.3 Vũ Tuấn Đạt (`25280097`)

Phụ trách tính chỉ số tài chính bằng NumPy/pandas, tổng hợp kết quả, vẽ 4 biểu đồ và viết `notebooks/1.0-khao-sat-ban-dau.ipynb`.

```python
# src/sec_genai/phan_tich.py
class BoPhanTich:                                             # quan he chua: nhan CauHinh
    def __init__(self, cau_hinh: CauHinh) -> None: ...
    def tinh_chi_so_nam(self, df: pd.DataFrame) -> pd.DataFrame: ...
    def tinh_thay_doi_doanh_nghiep(self, df_nam: pd.DataFrame) -> pd.DataFrame: ...
    def tong_hop_theo(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame: ...
    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]: ...
    @property
    def moc_chia_giai_doan(self) -> tuple[int, int]: ...
    def __eq__(self, other: object) -> bool: ...
    def __repr__(self) -> str: ...

def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame: ...
def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]: ...

# src/sec_genai/bieu_do.py
class BoVeBieuDo:                                             # quan he chua: nhan CauHinh
    def __init__(self, cau_hinh: CauHinh) -> None: ...
    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]: ...
    def __repr__(self) -> str: ...

def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]: ...
```

Bốn biểu đồ xuất vào `thu_muc_ra` (≥ 150 dpi, đủ nhãn trục, đơn vị, chú giải, không `plt.show()`, đóng figure sau khi lưu): `h1_capex_rd_theo_nganh.png` (cột nhóm 2 giai đoạn theo GICS), `h2_bien_loi_nhuan_tang_truong.png` (thanh ngang xếp hạng mức thay đổi theo doanh nghiệp), `h3_ho_so_genai_theo_nam.png` (đường xu hướng hồ sơ GenAI 2018–2026 theo ngành), `h4_tuong_quan_genai_dau_tu.png` (scatter số hồ sơ GenAI 2023–2026 với `delta_capex_pct`).

Trong `tests/test_phan_tich.py` (≥ 4 test) và `tests/test_bieu_do.py` (≥ 2 test dùng `tmp_path`), phủ cả ca thường và ca biên (`ThieuCotError`, `LoiDuLieuError` với bảng rỗng).

## 5. Chú thích thuật ngữ tài chính & công thức

**Thuật ngữ SEC & S&P 500:**
`SEC EDGAR` là hệ thống báo cáo bắt buộc của Ủy ban Chứng khoán Mỹ. `CIK` là mã công ty 10 chữ số duy nhất (không bị trùng như cổ phiếu đa hạng `GOOG`/`GOOGL`). `XBRL (us-gaap)` là tên thẻ kế toán chuẩn Mỹ (cùng 1 chỉ tiêu nhưng doanh nghiệp có thể dùng nhiều tag khác nhau). `10-K` là báo cáo cả năm đã kiểm toán; `10-Q` là báo cáo quý thường chứa số liệu cộng dồn từ đầu năm (`YTD`) và thiếu quý 4 riêng; `10-Q/A` là bản sửa đổi; `8-K` là báo cáo sự kiện lớn. Trong `10-K` luôn lặp lại số liệu 2 năm trước để đối chiếu nên phải giữ bản có ngày nộp (`filed`) mới nhất. `GICS` là chuẩn phân ngành 2 cấp (`Sector` và `Sub-Industry`).

**Các chỉ tiêu gốc (đơn vị: USD):**
`revenue` là doanh thu bán hàng và dịch vụ. `capex` (Capital Expenditure) là tiền đầu tư tài sản cố định dài hạn như trung tâm dữ liệu AI, máy chủ, nhà máy chip. `rd` (Research & Development) là chi phí nghiên cứu phát triển công nghệ/sản phẩm mới (riêng `AMZN` không tách tag GAAP nên giữ `NaN`, không điền `0`). `net_income` là lợi nhuận ròng sau thuế.

**Công thức dùng trong mã:**

```text
nam_tai_chinh      = (start + (end - start) / 2).year           # tranh va cham nam 53 tuan (VD: JNJ)
capex_pct          = (capex / revenue) * 100                    # don vi: %
rd_pct             = (rd / revenue) * 100                       # don vi: %
bien_ln_pct        = (net_income / revenue) * 100               # don vi: %
tang_truong_dt_pct = (revenue_t - revenue_{t-1}) / revenue_{t-1} * 100

delta_X            = mean(X trong 2023..2026) - mean(X trong 2018..2022)
                     # don vi: diem phan tram (dpt). VD: 10% -> 15% la +5 dpt

pearson            = s1.corr(s2)                                # tuong quan tuyen tinh [-1, 1]
spearman           = s1.rank().corr(s2.rank())                  # tuong quan thu hang, it nhay ngoai lai, khong can scipy
```

## 6. Quy ước phối hợp & Git

Sơn chốt trước `cau_hinh.yaml`, `lop_co_so.py` và `tests/du_lieu_mau/` lên `main` để Khoa và Đạt kéo về code song song trên nhánh riêng (`feat/nap-du-lieu`, `feat/lam-sach`, `feat/phan-tich-bieu-do`). Mỗi thành viên cố định đúng 1 cặp `git config user.name` / `user.email`, viết docstring đúng khuôn mục 5.6 đề bài, và cài các gói `pandas`, `numpy`, `pyyaml`, `matplotlib`, `pytest` rồi ghim lại bằng `pip freeze > requirements.txt`.
