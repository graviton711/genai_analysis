from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

from sec_genai import ve_bieu_do
from sec_genai.bieu_do import BoVeBieuDo
from sec_genai.phan_tich import BoPhanTich
from sec_genai.lop_co_so import LoiDuLieuError, ThieuCotError

DUONG_DAN_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "mau_du_lieu_sach.csv"


@pytest.fixture
def df_mau() -> pd.DataFrame:
    """Đọc bảng sạch mẫu, giữ nguyên mã CIK."""
    return pd.read_csv(DUONG_DAN_MAU, dtype={"cik": str})


def test_ve_bieu_do_xuat_bon_hinh(df_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Kiểm tra tên, định dạng và độ phân giải của cả bốn ảnh."""
    thu_muc = tmp_path / "hinh"
    tep = ve_bieu_do(df=df_mau, thu_muc_ra=str(thu_muc))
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


def test_ve_bieu_do_bang_rong(df_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Kiểm tra bảng rỗng gây ra lỗi trước khi ghi ảnh."""
    with pytest.raises(LoiDuLieuError):
        ve_bieu_do(df_mau.iloc[:0], tmp_path)
    assert not list(tmp_path.glob("*.png"))


def test_ve_bieu_do_thieu_cot(df_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Kiểm tra lỗi thiếu cột số hồ sơ theo năm."""
    with pytest.raises(ThieuCotError, match="so_ho_so_genai_nam"):
        ve_bieu_do(df_mau.drop(columns="so_ho_so_genai_nam"), tmp_path)


def test_ve_bieu_do_ho_so_khi_thieu_nam_tai_chinh(df_mau: pd.DataFrame) -> None:
    """Đếm cả hồ sơ năm thiếu tài chính, loại CIK ngoài mẫu và tránh nhân theo số kỳ."""
    nam = BoPhanTich().tinh_chi_so_nam(df_mau)
    nvda = nam[nam["symbol"] == "NVDA"]
    nganh = nvda["nhom_nganh"].iloc[0]
    ho_so = pd.DataFrame({
        "cik": ["0001045810", "0001045810", "0000000000"],
        "nam_nop": [2024, 2025, 2025],
        "so_ho_so_genai_nam": [12, 6, 99],
    })
    mau = {}
    for ten_nganh in nam["nhom_nganh"].unique():
        mau[ten_nganh] = "blue"
    hinh = BoVeBieuDo(ho_so=ho_so)._ve_ho_so(nam, mau)
    # Đọc số hồ sơ trực tiếp từ các điểm trên biểu đồ H3.
    tong = 0
    theo_nam = {}
    for duong in hinh.axes[0].lines:
        so_ho_so = duong.get_ydata()
        tong += sum(so_ho_so)
        if duong.get_label() == nganh:
            cac_nam = duong.get_xdata()
            for i in range(len(cac_nam)):
                theo_nam[cac_nam[i]] = so_ho_so[i]

    assert theo_nam[2024] == 12
    assert theo_nam[2025] == 6
    assert tong == 18


def test_khong_cong_lap_ho_so_efts(df_mau, tmp_path):
    # Hai dòng cùng công ty và năm có thể làm số hồ sơ tăng gấp đôi.
    ho_so = pd.DataFrame({
        "cik": ["0001045810", "0001045810"],
        "nam_nop": [2025, 2025],
        "so_ho_so_genai_nam": [6, 6],
    })
    bo_ve = BoVeBieuDo(ho_so=ho_so)
    with pytest.raises(LoiDuLieuError, match="Trùng"):
        bo_ve.ve_tat_ca(df_mau, tmp_path)


def test_h2_co_chu_giai_tang_giam(df_mau: pd.DataFrame) -> None:
    """Hình 2 phải có chú giải Tăng/Giảm trong ảnh, đúng màu thanh đang vẽ."""
    dn = BoPhanTich().tinh_thay_doi_doanh_nghiep(BoPhanTich().tinh_chi_so_nam(df_mau))
    hinh = BoVeBieuDo()._ve_hieu_qua(dn)
    chu_thich = []
    cac_handle = []
    for ax in hinh.axes:
        leg = ax.get_legend()
        if leg is not None:
            chu_thich.extend(t.get_text() for t in leg.get_texts())
            cac_handle.extend(leg.legend_handles)
    for leg in hinh.legends:
        chu_thich.extend(t.get_text() for t in leg.get_texts())
        cac_handle.extend(leg.legend_handles)
    assert {"Tăng", "Giảm"} <= set(chu_thich)
    # Màu ô chú giải phải khớp màu thanh: xanh #008476 (tăng), cam #bd502d (giảm).
    from matplotlib.colors import to_hex

    mau_theo_nhan = {nhan: to_hex(h.get_facecolor()) for nhan, h in zip(chu_thich, cac_handle)}
    assert mau_theo_nhan["Tăng"] == "#008476"
    assert mau_theo_nhan["Giảm"] == "#bd502d"


def test_mac_dinh_khong_phu_thuoc_thu_muc_lam_viec(df_mau, tmp_path, monkeypatch):
    # Không có cau_hinh.yaml trong cwd: cấu hình mặc định vẫn đọc từ gốc kho.
    monkeypatch.chdir(tmp_path)
    assert not (tmp_path / "cau_hinh.yaml").exists()
    assert repr(BoVeBieuDo()) == "BoVeBieuDo(dpi=150)"
    tep = ve_bieu_do(df_mau, tmp_path / "hinh")
    assert len(tep) == 4
    assert all(p.is_file() for p in tep)
