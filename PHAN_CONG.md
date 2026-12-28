# Phân công công việc — Nhóm 29

## 1. Bảng phân công

*(Cập nhật ngày 28/12/2026: cột số commit khớp `git shortlog -sn main` (58 commit, đã tính cả commit chốt này, mã nguồn báo cáo LaTeX và chú giải Hình 2); mỗi thành viên đều đạt ≥ 10 commit.)*

| MSSV | Họ tên | Các mô-đun và lớp phụ trách | Số commit |
| --- | --- | --- | --- |
| 25280041 | Phan Đặng Thái Sơn | `cau_hinh.yaml`, `cau_hinh.py` (`CauHinh`), `lop_co_so.py` (`BoNapDuLieu`, `LoiDuAnError`), `nap.py` (`NapSecFacts`, `NapSecEfts`, `NapSp500Csv`, `BoHopNhatNguon`, `nap_du_lieu`), `__init__.py`, `chay.py`, `tests/test_nap.py`, `tests/test_chay.py`, `pyproject.toml`, `tai_lieu/bao_cao_latex/` (mã nguồn báo cáo) | 26 |
| 25280021 | Trần Đăng Khoa | `lam_sach.py` (`BoLamSach`, `lam_sach`, `thong_ke_lam_sach`), `tests/test_lam_sach.py`, `tai_lieu/tu_dien_du_lieu.md` | 10 |
| 25280097 | Vũ Tuấn Đạt | `phan_tich.py` (`BoPhanTich`, `tong_hop`, `tra_loi_cau_hoi`), `bieu_do.py` (`BoVeBieuDo`, `ve_bieu_do`), `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `notebooks/1.0-khao-sat-ban-dau.ipynb` | 22 |

> Cột số commit đếm bằng `git shortlog -sn main` = 58 commit trên `main` (đã tính cả commit chốt này, mã nguồn báo cáo LaTeX và chú giải Hình 2). Ánh xạ danh tính: `graviton711` 24 + `Shan` 2 (2 merge commit `65fd375`, `ce1b2ea`) → Sơn 26; `Vu Tuan Dat` 1 + `chokople` 21 (cùng email `datvubsn@gmail.com`) → Đạt 22; `TKhoa1979` 10 → Khoa 10. Cả 3 thành viên đều đạt mốc tối thiểu 10 commit.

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
[Sơn: nap_du_lieu()] -> [Khoa: lam_sach()]  (17 cột)
  cik, symbol, ten_cong_ty, gics_sector, gics_sub_industry, nhom_nganh,
  tag, unit, form, fy, fp, start, end, filed, val,
  so_ho_so_genai_nam, tong_ho_so_genai_23_26

[Khoa: lam_sach()] -> [Đạt: tong_hop() / tra_loi_cau_hoi() / ve_bieu_do()]  (12 cột)
  cik, symbol, ten_cong_ty, gics_sector, gics_sub_industry, nhom_nganh,
  chi_tieu, nam_tai_chinh, val, so_ho_so_genai_nam,
  tong_ho_so_genai_23_26, giai_doan
```

## 4. Khung lớp và hàm cần code theo từng thành viên

### 4.1 Phan Đặng Thái Sơn (`25280041`)

Phụ trách cấu hình, hệ ngoại lệ, lớp trừu tượng nạp dữ liệu, hợp nhất 3 nguồn và điểm vào `chay.py`.

```python
# src/sec_genai/lop_co_so.py
class LoiDuAnError(Exception): ...         # Ngoại lệ gốc của toàn dự án
class LoiCauHinhError(LoiDuAnError): ...   # Lỗi khi thiếu tệp hoặc thiếu khóa trong cau_hinh.yaml
class ThieuCotError(LoiDuAnError): ...     # Lỗi khi DataFrame thiếu cột bắt buộc
class LoiDuLieuError(LoiDuAnError): ...    # Lỗi khi bảng rỗng, tệp không tồn tại, hoặc cột toàn NaN

class BoNapDuLieu(ABC):
    @abstractmethod
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...
    # Giao diện chung: mọi lớp con phải cài đè để đọc nguồn của mình thành DataFrame

    def kiem_tra_duong_dan(self, duong_dan: Path) -> None: ...
    # Kiểm tra tệp/thư mục có tồn tại không; không có thì phát LoiDuLieuError

    def kiem_tra_cot(self, df: pd.DataFrame, cot_can: list[str], ten_nguon: str) -> None: ...
    # Kiểm tra đủ các cột bắt buộc; thiếu cột nào thì phát ThieuCotError nêu rõ tên cột & nguồn

    def __repr__(self) -> str: ...
    # Trả chuỗi mô tả ngắn tên lớp để ghi log và debug (VD: "NapSecFacts()")


# src/sec_genai/cau_hinh.py
class CauHinh:
    @classmethod
    def tu_yaml(cls, duong_dan: str | Path) -> "CauHinh": ...
    # Đọc tệp cau_hinh.yaml, kiểm tra đủ khóa bắt buộc và trả về đối tượng CauHinh

    @property
    def anh_xa_tag(self) -> dict[str, list[str]]: ...
    # Trả bảng ánh xạ từ 4 chỉ tiêu chuẩn (revenue, rd, capex, net_income) sang danh sách tag XBRL

    @property
    def seed(self) -> int: ...
    # Trả giá trị seed cố định để đảm bảo chạy lại ra đúng kết quả

    def __getitem__(self, khoa: str) -> object: ...
    # Cho phép truy cập nhanh tham số kiểu cau_hinh["nam_bat_dau"]; không có khóa thì phát LoiCauHinhError

    def __eq__(self, other: object) -> bool: ...
    # So sánh 2 đối tượng CauHinh có cùng nội dung cấu hình hay không (dùng trong pytest)

    def __repr__(self) -> str: ...
    # Trả mô tả ngắn cấu hình đang nạp để ghi nhật ký (VD: "CauHinh(seed=20262, nam=2018..2026)")


# src/sec_genai/nap.py
class NapSecFacts(BoNapDuLieu):
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...
    # Đọc 1 tệp hoặc cả thư mục JSON companyfacts, làm phẳng nhánh us-gaap thành bảng phẳng

    @staticmethod
    def chuan_hoa_cik(cik: int | str) -> str: ...
    # Đổi mọi dạng CIK (int hoặc chuỗi ngắn) thành chuỗi đúng 10 chữ số đệm 0 ở đầu (VD: "0001045810")

class NapSecEfts(BoNapDuLieu):
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...
    # Đọc offline các tệp JSON trong efts/, đếm số hồ sơ nhắc GenAI theo từng cặp (cik, năm nộp)

class NapSp500Csv(BoNapDuLieu):
    def nap(self, duong_dan: Path) -> pd.DataFrame: ...
    # Đọc sp500_constituents.csv, chuẩn hóa CIK và đổi tên cột sang không dấu (gics_sector, ...)

class BoHopNhatNguon:  # Quan hệ chứa: nhận CauHinh và 3 đối tượng BoNapDuLieu qua __init__
    def __init__(
        self,
        cau_hinh: CauHinh,
        nap_facts: BoNapDuLieu,
        nap_efts: BoNapDuLieu,
        nap_sp500: BoNapDuLieu,
    ) -> None: ...

    def hop_nhat(self, thu_muc_tho: Path) -> pd.DataFrame: ...
    # Nạp 3 nguồn, khử trùng CIK bảng S&P 500 trước khi merge; ánh xạ GICS Sub-Industry -> nhom_nganh (4 nhóm × 11 DN);
    # ghép so_ho_so_genai_nam theo (cik, năm) và tong_ho_so_genai_23_26 trực tiếp theo cik để không rơi hồ sơ năm 2026

def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame: ...
# Hàm vỏ mỏng công khai (không ghi tệp): nhận thư mục thì gọi BoHopNhatNguon, nhận tệp lẻ thì gọi lớp con tương ứng
```

Ngoài ra, các mô-đun `src/sec_genai/cau_hinh.py`, `src/sec_genai/lop_co_so.py`, `src/sec_genai/nap.py`, `src/sec_genai/lam_sach.py`, `src/sec_genai/phan_tich.py`, `src/sec_genai/bieu_do.py`, `src/sec_genai/__init__.py` (xuất đúng 6 hàm công khai, nạp lười từng hàm), `chay.py` (nạp EFTS một lần trong `tat-ca`), 5 tệp kiểm thử `tests/test_nap.py`, `tests/test_lam_sach.py`, `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `tests/test_chay.py` (64 trường hợp kiểm thử từ 62 hàm test), `notebooks/1.0-khao-sat-ban-dau.ipynb`, `tai_lieu/BAO_CAO.pdf`, `tai_lieu/bao_cao_latex/` (mã nguồn báo cáo LaTeX), `tai_lieu/tu_dien_du_lieu.md` (bản mở rộng 112 dòng, quy tắc `filed` sớm nhất rồi thứ tự tag trong `cau_hinh.yaml`) đã có đầy đủ trên `main` ngày 27–28/12/2026.

### 4.2 Trần Đăng Khoa (`25280021`)

Phụ trách làm sạch 4 nhóm khuyết tật XBRL, thống kê trước/sau và viết `tai_lieu/tu_dien_du_lieu.md`.

```python
# src/sec_genai/lam_sach.py
class BoLamSach:  # Quan hệ chứa: nhận CauHinh qua __init__
    def __init__(self, cau_hinh: CauHinh) -> None: ...

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame: ...
    # Chạy đủ 5 bước làm sạch trên bản sao df.copy() (không sửa df gốc, gọi 2 lần ra kết quả như nhau)

    @property
    def bao_cao_gan_nhat(self) -> dict[str, int]: ...
    # Trả từ điển 4 con số thống kê (thiếu, trùng, sai kiểu, chuẩn hóa) của lần chạy xu_ly() gần nhất

    def __repr__(self) -> str: ...
    # Trả mô tả ngắn tham số lọc để ghi log (VD: "BoLamSach(nam=2018..2026, ky=330..385d)")

def lam_sach(df: pd.DataFrame) -> pd.DataFrame: ...
# Hàm vỏ mỏng công khai: tạo BoLamSach rồi gọi xu_ly(df); không ghi tệp, không làm đổi df truyền vào

def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]: ...
# Hàm vỏ mỏng công khai: trả từ điển đúng 4 khóa số nguyên:
# {"gia_tri_thieu": int, "ban_ghi_trung": int, "kieu_sai": int, "danh_muc_chuan_hoa": int}
```

Thứ tự 5 bước trong `BoLamSach.xu_ly`: (1) kiểm tra bảng rỗng / thiếu cột / cột giá trị toàn thiếu; (2) ép kiểu ngày & số, loại ngày lỗi ngoài `[2017, 2026]` như `2199-12-31`; (3) chuẩn hóa `unit` về chữ thường (`usd`) và ánh xạ tag XBRL về 4 tên chuẩn (`revenue`, `rd`, `capex`, `net_income`); (4) loại dòng thiếu `start/end/val`, lọc `form == "10-K"` dài `330–385` ngày, gán `nam_tai_chinh` theo ngày giữa kỳ và chia `giai_doan` (`2018-2022`, `2023-2026`); (5) khử trùng theo `(cik, chi_tieu, nam_tai_chinh)`: lấy bản nộp đầu tiên (`filed` sớm nhất) trước, rồi ưu tiên tag theo thứ tự trong `anh_xa_tag` của `cau_hinh.yaml` (tag đứng trước ưu tiên hơn, tức `uu_tien` nhỏ hơn thắng).

Trong `tests/test_lam_sach.py` (chạy trên `tests/du_lieu_mau/mau_hop_nhat_tho.csv`), viết tối thiểu 6 test: đủ 3 ca biên bắt buộc (`test_lam_sach_bang_rong`, `test_lam_sach_thieu_cot`, `test_lam_sach_cot_toan_thieu` dùng `pytest.raises`), kiểm tra bất biến đầu vào, xử lý năm 53 tuần / ngày `2199-12-31`, và **kiểm thử bất biến** so sánh `thong_ke_lam_sach` với đáp số tính tay. Hiện `tests/test_lam_sach.py` có 12 test.

### 4.3 Vũ Tuấn Đạt (`25280097`)

Phụ trách tính chỉ số tài chính bằng NumPy/pandas, tổng hợp kết quả, vẽ 4 biểu đồ và viết `notebooks/1.0-khao-sat-ban-dau.ipynb`.

```python
# src/sec_genai/phan_tich.py
class BoPhanTich:  # Quan hệ chứa: nhận CauHinh qua __init__
    def __init__(self, cau_hinh: CauHinh) -> None: ...

    def tinh_chi_so_nam(self, df: pd.DataFrame) -> pd.DataFrame: ...
    # Xoay bảng về 1 dòng/(cik, nam_tai_chinh), tính vector hóa capex_pct, rd_pct, bien_ln_pct, tang_truong_dt_pct

    def tinh_thay_doi_doanh_nghiep(self, df_nam: pd.DataFrame) -> pd.DataFrame: ...
    # Tính chênh lệch delta (2023–2026 trừ 2018–2022, đơn vị đpt) và giữ cột tong_ho_so_genai_23_26 theo từng công ty

    def tong_hop_theo(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame: ...
    # Nhóm dữ liệu theo danh sách cột `theo` (thiếu cột thì phát ThieuCotError), tính trung bình/trung vị/độ lệch chuẩn

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]: ...
    # Trả từ điển các số liệu chốt (gồm tương quan Pearson & Spearman) để ghi vào khóa "ket_qua" của tom_tat.json

    @property
    def moc_chia_giai_doan(self) -> tuple[int, int]: ...
    # Trả cặp mốc chia giai đoạn đọc từ cấu hình (VD: (2022, 2023))

    def __repr__(self) -> str: ...
    # Trả chuỗi mô tả ngắn để ghi log (VD: "BoPhanTich(moc=2018-2022 vs 2023-2026)")

def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame: ...
# Hàm vỏ mỏng công khai: tạo BoPhanTich rồi gọi tong_hop_theo(df, theo)

def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]: ...
# Hàm vỏ mỏng công khai: tạo BoPhanTich rồi gọi tra_loi(df)


# src/sec_genai/bieu_do.py
class BoVeBieuDo:  # Quan hệ chứa: nhận CauHinh qua __init__
    def __init__(self, cau_hinh: CauHinh | None = None, ho_so: pd.DataFrame | None = None) -> None: ...
    # Khi cau_hinh bỏ trống thì đọc cau_hinh.yaml theo vị trí tệp nguồn; ho_so là bảng EFTS tùy chọn

    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]: ...
    # Vẽ và lưu 4 ảnh .png (>= 150 dpi, không plt.show()) vào thu_muc_ra; trả danh sách đường dẫn tệp đã tạo

    def __repr__(self) -> str: ...
    # Trả mô tả ngắn để ghi log (VD: "BoVeBieuDo(dpi=150)")

def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]: ...
# Hàm vỏ mỏng công khai: chỉ ghi tệp biểu đồ vào thu_muc_ra và trả list[Path]
```

Bốn biểu đồ xuất vào `thu_muc_ra` (≥ 150 dpi, đủ nhãn trục, đơn vị, chú giải, không `plt.show()`, đóng figure sau khi lưu): `h1_capex_rd_theo_nganh.png` (cột nhóm 2 giai đoạn theo GICS), `h2_bien_loi_nhuan_tang_truong.png` (thanh ngang xếp hạng mức thay đổi theo doanh nghiệp), `h3_ho_so_genai_theo_nam.png` (đường xu hướng hồ sơ GenAI 2018–2026 theo ngành), `h4_tuong_quan_genai_dau_tu.png` (scatter số hồ sơ GenAI 2023–2026 với `delta_capex_pct`).

Trong `tests/test_phan_tich.py` (≥ 4 test; hiện 24 test) và `tests/test_bieu_do.py` (≥ 2 test dùng `tmp_path`; hiện 9 test), chạy trên `tests/du_lieu_mau/mau_du_lieu_sach.csv`, phủ cả ca thường và ca biên (`ThieuCotError`, `LoiDuLieuError` với bảng rỗng). Toàn bộ suite hiện có 64 trường hợp kiểm thử từ 62 hàm test (`pytest -q`: 64 passed).

## 5. Chú thích thuật ngữ tài chính & công thức

### 5.1 Thuật ngữ nguồn dữ liệu SEC & S&P 500

**SEC EDGAR:** Hệ thống lưu trữ và công bố báo cáo tài chính bắt buộc của Ủy ban Chứng khoán Mỹ (SEC) đối với mọi doanh nghiệp niêm yết tại Mỹ.

**CIK (Central Index Key):** Mã định danh duy nhất gồm 10 chữ số do SEC cấp cho mỗi công ty (VD: NVIDIA là `0001045810`). Khác với mã cổ phiếu (`symbol`) có thể bị đổi hoặc trùng nhiều hạng cổ phiếu (`GOOG`/`GOOGL`), `CIK` cố định nên dùng làm khóa ghép chính.

**XBRL & Tag (`us-gaap`):** Chuẩn gắn thẻ dữ liệu số trong báo cáo tài chính Mỹ. Mỗi khoản mục (doanh thu, R&D...) gắn một tên thẻ (`tag`), nhưng các doanh nghiệp khác nhau có thể dùng tên thẻ khác nhau cho cùng một khoản mục (cần bảng ánh xạ trong `cau_hinh.yaml`).

**`10-K`:** Báo cáo tài chính **thường niên (cả năm)** đã kiểm toán — nguồn chính để tính các chỉ tiêu theo năm trong đồ án.

**`10-Q` & `YTD`:** Báo cáo tài chính **theo quý** (chưa kiểm toán), thường chứa số liệu cộng dồn từ đầu năm (`Year-To-Date`: 6 tháng, 9 tháng) và không có quý 4 riêng, nên bị loại khi tính chỉ tiêu năm.

**`10-Q/A`, `10-K/A`:** Bản nộp **sửa đổi / đính chính** của báo cáo trước đó.

**`8-K`:** Báo cáo **sự kiện trọng yếu** (ra mắt sản phẩm AI lớn, hợp tác chiến lược, thay đổi lãnh đạo...), dùng cùng `10-K`/`10-Q` để đếm mật độ hồ sơ đề cập Generative AI.

**Kỳ so sánh & ngày `filed`:** Mỗi bản `10-K` luôn in lại số liệu 2 năm trước để đối chiếu, làm cùng một năm bị lặp lại nhiều dòng trong JSON; cần lấy bản nộp đầu tiên (`filed` sớm nhất) cho mỗi `(cik, chỉ tiêu, năm tài chính)`, rồi phân xử giữa các tag đồng nghĩa theo thứ tự ưu tiên khai báo trong `cau_hinh.yaml` (tag đứng trước thắng). Cách này giữ số liệu gốc nhất quán giữa các năm và loại các bản restated nộp sau.

**Năm tài chính 53 tuần:** Một số công ty kết thúc năm vào cuối tháng 12 hoặc đầu tháng 1 năm sau (VD: FY2020 của `JNJ` chạy từ `2019-12-30` đến `2021-01-03`). Lấy năm theo ngày giữa kỳ giúp tránh va chạm với FY2021.

**GICS:** Chuẩn phân ngành toàn cầu gồm 2 cấp dùng để so sánh nhóm doanh nghiệp: ngành lớn (`GICS Sector`) và phân ngành chi tiết (`GICS Sub-Industry`).

### 5.2 Các chỉ tiêu tài chính gốc (đơn vị: USD)

**`revenue` (Doanh thu):** Tổng tiền bán hàng hóa và cung cấp dịch vụ trong năm tài chính.

**`capex` (Chi tiêu vốn — Capital Expenditure):** Tiền đầu tư mua sắm, xây dựng tài sản cố định dài hạn (trung tâm dữ liệu AI, máy chủ GPU, nhà máy sản xuất chip, thiết bị).

**`rd` (Nghiên cứu & Phát triển — Research & Development):** Chi phí nghiên cứu công nghệ, mô hình, sản phẩm mới. Riêng `AMZN` không tách tag R&D chuẩn GAAP mà gộp chung vào khoản mục công nghệ & hạ tầng nên giữ `NaN` (không điền `0`).

**`net_income` (Lợi nhuận ròng):** Lợi nhuận cuối cùng sau khi trừ mọi chi phí hoạt động, R&D, lãi vay và thuế.

### 5.3 Công thức dùng trong mã

```text
nam_tai_chinh      = (start + (end - start) / 2).year           # Tránh va chạm năm 53 tuần (VD: JNJ)
capex_pct          = (capex / revenue) * 100                    # Đơn vị: %
rd_pct             = (rd / revenue) * 100                       # Đơn vị: %
bien_ln_pct        = (net_income / revenue) * 100               # Đơn vị: %
tang_truong_dt_pct = (revenue_t - revenue_{t-1}) / revenue_{t-1} * 100

delta_X            = mean(X trong 2023..2026) - mean(X trong 2018..2022)
                     # Đơn vị: điểm phần trăm (đpt). VD: 10% -> 15% là +5 đpt

pearson            = s1.corr(s2)                                # Tương quan tuyến tính trong [-1, 1]
spearman           = s1.rank().corr(s2.rank())                  # Tương quan thứ hạng, ít nhạy ngoại lai, không cần scipy
```

## 6. Quy ước phối hợp & Git

Sơn chốt trước `cau_hinh.yaml`, `lop_co_so.py` và `tests/du_lieu_mau/` lên `main` để Khoa và Đạt kéo về code song song trên nhánh riêng (`feat/nap-du-lieu`, `feat/lam-sach`, `feat/phan-tich-bieu-do`). Mỗi thành viên cố định đúng 1 cặp `git config user.name` / `user.email`, viết docstring đúng khuôn mục 5.6 đề bài, và cài các gói `pandas`, `numpy`, `pyyaml`, `matplotlib`, `pytest` rồi ghim lại bằng `pip freeze > requirements.txt`.
