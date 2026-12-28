"""Kiem thu chay.py ve viec tai dung mot bang EFTS trong lan chay tat-ca."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

GOC = Path(__file__).resolve().parent.parent
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))

import chay  # noqa: E402
from sec_genai.cau_hinh import CauHinh  # noqa: E402
from sec_genai.nap import NapSecEfts  # noqa: E402

DUONG_DAN_SACH_MAU = (
    Path(__file__).resolve().parent / "du_lieu_mau" / "mau_du_lieu_sach.csv"
)
THU_MUC_RAW_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "raw_mau"
CAU_HINH = CauHinh.tu_yaml(GOC / "cau_hinh.yaml")

HO_SO_MAU = pd.DataFrame(
    {
        "cik": ["0001045810", "0001045810"],
        "nam_nop": [2024, 2025],
        "so_ho_so_genai_nam": [12, 6],
    }
)


@pytest.fixture
def df_mau() -> pd.DataFrame:
    return pd.read_csv(DUONG_DAN_SACH_MAU, dtype={"cik": str})


def _gia_lap_duong_dan(tmp_path: Path, monkeypatch, df_sach: pd.DataFrame) -> dict:
    bang = {
        "raw": THU_MUC_RAW_MAU,
        "efts": tmp_path / "efts",
        "interim_hop_nhat": tmp_path / "hop_nhat.csv",
        "processed_sach": tmp_path / "du_lieu_sach.csv",
        "hinh": tmp_path / "hinh",
        "tom_tat": tmp_path / "tom_tat.json",
    }
    monkeypatch.setattr(chay, "_lay_duong_dan", lambda cau_hinh, khoa: bang[khoa])
    monkeypatch.setattr(chay, "_doc_csv", lambda duong_dan: df_sach)
    return bang


def test_chay_bieu_do_truyen_ho_so_khong_nap_lai_efts(df_mau, tmp_path, monkeypatch):
    """Truyen bang EFTS san thi _chay_bieu_do khong goi NapSecEfts.nap."""
    _gia_lap_duong_dan(tmp_path, monkeypatch, df_mau)

    def _nap_bat_hop_le(self, duong_dan):
        raise AssertionError("Khong duoc nap lai EFTS khi da truyen ho_so")

    monkeypatch.setattr(NapSecEfts, "nap", _nap_bat_hop_le)

    ket_qua = chay._chay_bieu_do(CAU_HINH, ho_so=HO_SO_MAU.copy())

    assert len(ket_qua["hinh"]) == 4
    assert len(list((tmp_path / "hinh").glob("*.png"))) == 4


def test_chay_bieu_do_khong_truyen_ho_so_tu_nap_efts(df_mau, tmp_path, monkeypatch):
    """Khong truyen ho_so (chay doc lap) thi _chay_bieu_do tu nap EFTS mot lan."""
    bang = _gia_lap_duong_dan(tmp_path, monkeypatch, df_mau)
    dem: list[Path] = []

    def _nap_dem(self, duong_dan):
        dem.append(Path(duong_dan))
        return HO_SO_MAU.copy()

    monkeypatch.setattr(NapSecEfts, "nap", _nap_dem)

    ket_qua = chay._chay_bieu_do(CAU_HINH)

    assert dem == [bang["efts"]]
    assert len(ket_qua["hinh"]) == 4
    assert len(list((tmp_path / "hinh").glob("*.png"))) == 4


def test_chay_tat_ca_chi_nap_efts_mot_lan(df_mau, tmp_path, monkeypatch):
    """Tat-ca tai EFTS tu tep that dung mot lan, dung chung cho nap va bieu-do."""
    bang = _gia_lap_duong_dan(tmp_path, monkeypatch, df_mau)
    bang["efts"] = THU_MUC_RAW_MAU / "efts"
    dem: list[Path] = []
    nap_goc = NapSecEfts.nap

    def _nap_dem(self, duong_dan):
        dem.append(Path(duong_dan))
        return nap_goc(self, duong_dan)

    monkeypatch.setattr(NapSecEfts, "nap", _nap_dem)
    monkeypatch.setattr(chay, "_ghi_csv", lambda df, duong_dan: None)
    monkeypatch.setattr(
        chay,
        "_chay_lam_sach",
        lambda cau_hinh: {
            "so_dong_tho": 0,
            "so_dong_sach": 0,
            "thong_ke_lam_sach": {},
        },
    )
    monkeypatch.setattr(
        chay,
        "_chay_phan_tich",
        lambda cau_hinh: {"ket_qua": {}, "bang": []},
    )
    tom_tat_ghi: dict = {}

    def _ghi_tom_tat_gia(cau_hinh, noi_dung):
        tom_tat_ghi.update(noi_dung)
        return tmp_path / "tom_tat.json"

    monkeypatch.setattr(chay, "_ghi_tom_tat", _ghi_tom_tat_gia)

    chay._chay_tat_ca(CAU_HINH)

    assert dem == [THU_MUC_RAW_MAU / "efts"]
    assert len(tom_tat_ghi["hinh"]) == 4
    assert len(list((tmp_path / "hinh").glob("*.png"))) == 4


def test_chay_ten_bang_theo_cau_hinh(df_mau, tmp_path, monkeypatch):
    """Ten 2 tep bang phai lay tu khoa ten_bang trong cau hinh."""
    du_lieu = yaml.safe_load((GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu["ten_bang"] = {
        "b1": "b1_tuy_chinh.csv",
        "b2": "b2_tuy_chinh.csv",
    }
    bang = {
        "processed_sach": tmp_path / "du_lieu_sach.csv",
        "bang": tmp_path / "bang",
    }
    monkeypatch.setattr(chay, "_lay_duong_dan", lambda cau_hinh, khoa: bang[khoa])
    monkeypatch.setattr(chay, "_doc_csv", lambda duong_dan: df_mau)

    ket_qua = chay._chay_phan_tich(CauHinh(du_lieu))

    assert (tmp_path / "bang" / "b1_tuy_chinh.csv").is_file()
    assert (tmp_path / "bang" / "b2_tuy_chinh.csv").is_file()
    assert ket_qua["bang"] == ["b1_tuy_chinh.csv", "b2_tuy_chinh.csv"]


def test_chay_bo_nap_efts_da_tai_tra_ban_sao(tmp_path):
    """Lop boc noi bo tra ban sao bang da tai, khong doc tep va khong chia se bien doi."""
    bo_nap = chay._NapEftsDaTai(HO_SO_MAU.copy())

    ket_qua = bo_nap.nap(tmp_path / "khong_ton_tai")

    pd.testing.assert_frame_equal(ket_qua, HO_SO_MAU)
    ket_qua.loc[0, "so_ho_so_genai_nam"] = 999
    assert bo_nap.nap(tmp_path / "khong_ton_tai").iloc[0]["so_ho_so_genai_nam"] == 12
    assert "da_tai" in repr(bo_nap)
