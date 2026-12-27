from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

from sec_genai import ve_bieu_do
from sec_genai.lop_co_so import LoiDuLieuError, ThieuCotError

DUONG_DAN_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "mau_du_lieu_sach.csv"


@pytest.fixture
def df_mau() -> pd.DataFrame:
    """Đọc bảng sạch mẫu, giữ nguyên mã CIK."""
    return pd.read_csv(DUONG_DAN_MAU, dtype={"cik": str})


def test_xuat_bon_hinh(df_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Kiểm tra tên, định dạng và độ phân giải của cả bốn ảnh."""
    thu_muc = tmp_path / "hinh"
    tep = ve_bieu_do(df_mau, str(thu_muc))
    assert tep == [
        thu_muc / "h1_capex_rd_theo_nganh.png",
        thu_muc / "h2_bien_loi_nhuan_tang_truong.png",
        thu_muc / "h3_ho_so_genai_theo_nam.png",
        thu_muc / "h4_tuong_quan_genai_dau_tu.png",
    ]
    for duong_dan in tep:
        with Image.open(duong_dan) as anh:
            assert anh.format == "PNG"
            assert min(anh.info["dpi"]) >= 150
            anh.verify()


def test_bang_rong(df_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Kiểm tra bảng rỗng gây ra lỗi trước khi ghi ảnh."""
    with pytest.raises(LoiDuLieuError):
        ve_bieu_do(df_mau.iloc[:0], tmp_path)
    assert not list(tmp_path.glob("*.png"))


def test_thieu_cot(df_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Kiểm tra lỗi thiếu cột số hồ sơ theo năm."""
    with pytest.raises(ThieuCotError, match="so_ho_so_genai_nam"):
        ve_bieu_do(df_mau.drop(columns="so_ho_so_genai_nam"), tmp_path)
