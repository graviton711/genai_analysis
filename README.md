# <Tên đề tài>

<!-- TODO: thay H1 bằng tên đề tài; đổi tên thư mục/repo thành nhom<NN>_<chu_de>.
     Tám tiêu đề H2 bên dưới phải giữ nguyên chữ và thứ tự như mục 6.1 của đề bài. -->

## Cau hoi phan tich

1. **TODO:** câu hỏi 1 — nêu rõ đơn vị phân tích, biến mục tiêu và phạm vi dữ liệu.
2. **TODO:** câu hỏi 2.
3. **TODO:** câu hỏi 3 (không quá 5 câu hỏi).

## Nguon du lieu

| Nguồn | Đường dẫn | Giấy phép | Ghi chú |
| --- | --- | --- | --- |
| **TODO:** tên nguồn | `data/raw/<ten_tep>` | **TODO** | **TODO** |
| **TODO:** nguồn ngoài | `data/external/<ten_tep>` | **TODO** | bảng tra cứu |

## Cach chay

Chạy từ thư mục gốc của kho mã, trên PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python chay.py
```

Đặt dữ liệu thô vào `data/raw/` trước khi chạy (xem mục **Nguon du lieu**). Toàn bộ đầu ra được sinh lại trong `ket_qua/`; xoá ba thư mục `data/interim/`, `data/processed/`, `ket_qua/` rồi chạy lại một lệnh trên phải tạo lại đủ.

Sau khi thêm hoặc đổi thư viện, ghim lại phiên bản:

```powershell
pip freeze > requirements.txt
```

## Cau truc thu muc

```text
<ten_repo>/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- .gitignore
|-- data/
|   |-- raw/
|   |-- external/
|   |-- interim/
|   `-- processed/
|-- src/
|   `-- nha_thau/
|       |-- __init__.py
|       |-- cau_hinh.py
|       |-- lop_co_so.py
|       |-- nap.py
|       |-- lam_sach.py
|       |-- phan_tich.py
|       `-- bieu_do.py
|-- tests/
|   |-- du_lieu_mau/
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/
|   |-- bang/
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

| Lớp | Tệp | Trách nhiệm |
| --- | --- | --- |
| **TODO:** `LopCoSo` | `src/nha_thau/lop_co_so.py` | **TODO:** một câu. |
| **TODO:** lớp con nạp dữ liệu | `src/nha_thau/nap.py` | **TODO:** một câu. |
| **TODO:** lớp làm sạch | `src/nha_thau/lam_sach.py` | **TODO:** một câu. |
| **TODO:** lớp phân tích | `src/nha_thau/phan_tich.py` | **TODO:** một câu. |
| **TODO:** lớp biểu đồ | `src/nha_thau/bieu_do.py` | **TODO:** một câu. |

Bảng này phải khớp với lớp thật trong mã.

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| --- | --- | --- |
| **TODO:** ví dụ thiếu giá trị ở cột giá | **TODO:** bỏ dòng / điền trung vị | **TODO:** vì sao |
| **TODO:** trùng bản ghi | **TODO** | **TODO** |
| **TODO:** kiểu dữ liệu sai | **TODO** | **TODO** |

Ghi kèm số liệu trước và sau khi làm sạch cho từng khuyết tật.

## Ket qua chinh

Các con số dưới đây phải trùng với `ket_qua/tom_tat.json`.

- **TODO:** câu trả lời cho câu hỏi 1 — `<số liệu>`.
- **TODO:** câu trả lời cho câu hỏi 2 — `<số liệu>`.
- **TODO:** câu trả lời cho câu hỏi 3 — `<số liệu>`.

Biểu đồ: `ket_qua/hinh/<ten_tep>.png`; bảng: `ket_qua/bang/<ten_tep>.csv`.

## Moi truong

- Python 3.12.8
- Windows 11 (10.0.26200)
- Cài đặt: `pip install -r requirements.txt`
