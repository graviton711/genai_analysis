from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

import yaml

from sec_genai import ve_bieu_do
from sec_genai.bieu_do import BoVeBieuDo
from sec_genai.cau_hinh import CauHinh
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
    # Đọc số hồ sơ từ đường chính (có nhãn nhóm ngành) của biểu đồ H3;
    # đoạn cuối năm 2026 được tách thành nét đứt/marker rỗng riêng.
    cac_duong_chinh = [d for d in hinh.axes[0].lines if d.get_label() in mau]
    tong = sum(sum(d.get_ydata()) for d in cac_duong_chinh)
    theo_nam = {}
    for duong in cac_duong_chinh:
        if duong.get_label() == nganh:
            for nam_x, so_ho_so in zip(duong.get_xdata(), duong.get_ydata()):
                theo_nam[nam_x] = so_ho_so

    assert theo_nam[2024] == 12
    assert theo_nam[2025] == 6
    assert tong == 18
    assert any(d.get_linestyle() == "--" for d in hinh.axes[0].lines)
    assert any("Năm cuối" in t.get_text() for t in hinh.axes[0].texts)


def test_ve_bieu_do_khong_cong_lap_ho_so_efts(df_mau, tmp_path):
    # Hai dòng cùng công ty và năm có thể làm số hồ sơ tăng gấp đôi.
    ho_so = pd.DataFrame({
        "cik": ["0001045810", "0001045810"],
        "nam_nop": [2025, 2025],
        "so_ho_so_genai_nam": [6, 6],
    })
    bo_ve = BoVeBieuDo(ho_so=ho_so)
    with pytest.raises(LoiDuLieuError, match="Trùng"):
        bo_ve.ve_tat_ca(df_mau, tmp_path)


def test_ve_bieu_do_h2_mot_panel_chu_giai_nhom_nganh(df_mau: pd.DataFrame) -> None:
    """Hình 2 chỉ còn một panel biên lợi nhuận, chú giải theo nhóm ngành."""
    dn = BoPhanTich().tinh_thay_doi_doanh_nghiep(BoPhanTich().tinh_chi_so_nam(df_mau))
    hinh = BoVeBieuDo()._ve_hieu_qua(dn)
    assert len(hinh.axes) == 1
    chu_thich = []
    for ax in hinh.axes:
        leg = ax.get_legend()
        if leg is not None:
            chu_thich.extend(t.get_text() for t in leg.get_texts())
    assert set(chu_thich) == set(dn["nhom_nganh"].unique())
    # MSFT có trong mẫu nên được chú thích ở đầu thanh; không cố định giá trị.
    assert any(t.get_text().startswith("MSFT (") for t in hinh.axes[0].texts)


def test_ve_bieu_do_h4_co_hoi_quy_va_chu_thich_tuong_quan(df_mau: pd.DataFrame) -> None:
    """Hình 4 có đường hồi quy, chữ Pearson/Spearman tính từ dữ liệu và chú thích điểm."""
    dn = BoPhanTich().tinh_thay_doi_doanh_nghiep(BoPhanTich().tinh_chi_so_nam(df_mau))
    mau = {ten: "blue" for ten in dn["nhom_nganh"].unique()}
    hinh = BoVeBieuDo()._ve_tuong_quan(dn, mau)
    ax = hinh.axes[0]
    noi_dung = " ".join(t.get_text() for t in ax.texts)
    assert "Pearson r =" in noi_dung
    assert "Spearman ρ =" in noi_dung
    assert "(n = 4)" in noi_dung
    assert "MSFT" in noi_dung
    assert any(line.get_label() == "Hồi quy tuyến tính" for line in ax.lines)
    leg = ax.get_legend()
    assert leg is not None
    assert "Hồi quy tuyến tính" in [t.get_text() for t in leg.get_texts()]


def test_ve_bieu_do_doi_ma_van_ve_duoc_va_chu_thich_theo_du_lieu(
    df_mau: pd.DataFrame, tmp_path: Path
) -> None:
    """Đổi toàn bộ mã doanh nghiệp: vẫn vẽ đủ bốn hình và chú thích động."""
    doi_ma = {
        "ORCL": "AA", "MSFT": "BB", "TXN": "CC", "IBM": "DD", "PLTR": "EE",
        "NVDA": "FF", "META": "GG", "JNJ": "HH",
    }
    df_doi = df_mau.copy()
    df_doi["symbol"] = df_doi["symbol"].map(lambda ma: doi_ma.get(ma, ma))

    tep = ve_bieu_do(df=df_doi, thu_muc_ra=str(tmp_path / "hinh_doi_ma"))
    assert len(tep) == 4
    assert all(p.is_file() for p in tep)

    bo = BoVeBieuDo()
    dn_goc = BoPhanTich().tinh_thay_doi_doanh_nghiep(
        BoPhanTich().tinh_chi_so_nam(df_mau)
    )
    dn_doi = BoPhanTich().tinh_thay_doi_doanh_nghiep(
        BoPhanTich().tinh_chi_so_nam(df_doi)
    )
    h2_goc = bo._ve_hieu_qua(dn_goc)
    h2_doi = bo._ve_hieu_qua(dn_doi)
    chu_thich_h2_doi = [t.get_text() for t in h2_doi.axes[0].texts]
    assert len(chu_thich_h2_doi) == len(h2_goc.axes[0].texts)
    # Mã mới của META (GG) có chênh lệch biên lớn nhất trong mẫu.
    assert any(t.startswith("GG (") for t in chu_thich_h2_doi)
    assert any(t.startswith("HH (") for t in chu_thich_h2_doi)

    mau = {ten: "blue" for ten in dn_doi["nhom_nganh"].unique()}
    h4_doi = bo._ve_tuong_quan(dn_doi, mau)
    noi_dung_doi = " ".join(t.get_text() for t in h4_doi.axes[0].texts)
    assert "BB" in noi_dung_doi
    assert "GG" in noi_dung_doi


def test_ve_bieu_do_ten_hinh_theo_cau_hinh(df_mau, tmp_path):
    """Ten 4 tep PNG phai lay tu khoa ten_hinh trong cau hinh."""
    du_lieu = yaml.safe_load(
        (Path(__file__).resolve().parents[1] / "cau_hinh.yaml").read_text(
            encoding="utf-8"
        )
    )
    du_lieu["ten_hinh"] = {
        "h1": "h1_tuy_chinh.png",
        "h2": "h2_tuy_chinh.png",
        "h3": "h3_tuy_chinh.png",
        "h4": "h4_tuy_chinh.png",
    }
    tep = BoVeBieuDo(CauHinh(du_lieu)).ve_tat_ca(df_mau, tmp_path / "hinh")

    assert [p.name for p in tep] == [
        "h1_tuy_chinh.png",
        "h2_tuy_chinh.png",
        "h3_tuy_chinh.png",
        "h4_tuy_chinh.png",
    ]


def test_ve_bieu_do_mac_dinh_khong_phu_thuoc_thu_muc_lam_viec(df_mau, tmp_path, monkeypatch):
    # Không có cau_hinh.yaml trong cwd: cấu hình mặc định vẫn đọc từ gốc kho.
    monkeypatch.chdir(tmp_path)
    assert not (tmp_path / "cau_hinh.yaml").exists()
    assert repr(BoVeBieuDo()) == "BoVeBieuDo(dpi=150)"
    tep = ve_bieu_do(df_mau, tmp_path / "hinh")
    assert len(tep) == 4
    assert all(p.is_file() for p in tep)
