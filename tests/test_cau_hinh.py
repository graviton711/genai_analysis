"""Kiem thu CauHinh: __eq__, khoa moi bat buoc va loi doc tep."""

from pathlib import Path

import pytest
import yaml

from sec_genai.cau_hinh import CauHinh
from sec_genai.lop_co_so import LoiCauHinhError

DUONG_DAN_YAML = Path(__file__).resolve().parents[1] / "cau_hinh.yaml"


def _cau_hinh_sua(**sua) -> CauHinh:
    """Nap cau_hinh.yaml roi ghi de cac khoa duoc chi dinh."""
    du_lieu = yaml.safe_load(DUONG_DAN_YAML.read_text(encoding="utf-8"))
    du_lieu.update(sua)
    return CauHinh(du_lieu)


def test_cau_hinh_eq_bang_nhau_va_khac_nhau():
    """Hai cau hinh cung noi dung thi bang nhau; khac noi dung thi khac."""
    mot = CauHinh.tu_yaml(DUONG_DAN_YAML)
    hai = CauHinh.tu_yaml(DUONG_DAN_YAML)
    khac = _cau_hinh_sua(seed=1)

    assert mot == hai
    assert not (mot != hai)
    assert mot != khac
    assert mot != "khong phai cau hinh"
    assert mot != 20262


def test_cau_hinh_khoa_moi_co_trong_yaml():
    """Cac khoa nguong/ten hinh/ten bang moi phai co gia tri mac dinh."""
    cau_hinh = CauHinh.tu_yaml(DUONG_DAN_YAML)

    assert cau_hinh["nguong_so_dn_tuong_quan_nganh"] == 3
    assert cau_hinh["so_dn_hang_dau_do_ben_vung"] == 2
    assert cau_hinh["so_nam_toi_thieu_trung_binh"] == 2
    assert cau_hinh["ten_hinh"] == {
        "h1": "h1_capex_rd_theo_nganh.png",
        "h2": "h2_bien_loi_nhuan_tang_truong.png",
        "h3": "h3_ho_so_genai_theo_nam.png",
        "h4": "h4_tuong_quan_genai_dau_tu.png",
    }
    assert cau_hinh["ten_bang"] == {
        "b1": "b1_tong_hop_theo_nganh_gics.csv",
        "b2": "b2_thay_doi_theo_doanh_nghiep.csv",
    }


def test_cau_hinh_tu_yaml_ma_hoa_loi(tmp_path):
    """Tep khong phai UTF-8 phai thanh LoiCauHinhError, khong tran loi tho."""
    tep = tmp_path / "loi.yaml"
    tep.write_bytes(b"\xff\xfe khong phai utf-8")

    with pytest.raises(LoiCauHinhError):
        CauHinh.tu_yaml(tep)
