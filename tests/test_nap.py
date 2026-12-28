"""Kiem thu bo nap du lieu SEC EDGAR (facts, EFTS) va bang S&P 500."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from sec_genai import nap_du_lieu
from sec_genai.cau_hinh import CauHinh
from sec_genai.lop_co_so import LoiDuLieuError, ThieuCotError
from sec_genai.nap import BoHopNhatNguon, NapSecEfts, NapSecFacts, NapSp500Csv

THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"
RAW_MAU = THU_MUC_MAU / "raw_mau"
CAU_HINH = CauHinh.tu_yaml(Path(__file__).resolve().parents[1] / "cau_hinh.yaml")
COT_HOP_NHAT = list(CAU_HINH["cot_hop_nhat"])


def test_nap_du_lieu_thu_muc_mau():
    df = nap_du_lieu(RAW_MAU)

    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == COT_HOP_NHAT
    assert len(df) == 19
    assert set(df["cik"]) == {"0000789019", "0001045810"}
    assert df["cik"].str.len().eq(10).all()
    assert df["nhom_nganh"].notna().all()
    assert (df.loc[df["cik"] == "0000789019", "nhom_nganh"] == "Phần mềm & Dịch vụ IT").all()
    assert (df.loc[df["cik"] == "0001045810", "nhom_nganh"] == "Bán dẫn & Thiết bị").all()

    nvda_2024 = df[
        (df["cik"] == "0001045810")
        & (df["tag"] == "Revenues")
        & (df["end"] == "2024-01-28")
    ]
    assert len(nvda_2024) == 1
    assert nvda_2024.iloc[0]["so_ho_so_genai_nam"] == 2
    assert nvda_2024.iloc[0]["tong_ho_so_genai_23_26"] == 3

    msft_2024 = df[
        (df["cik"] == "0000789019")
        & (df["tag"] == "RevenueFromContractWithCustomerExcludingAssessedTax")
        & (df["end"] == "2024-06-30")
    ]
    assert len(msft_2024) == 1
    assert msft_2024.iloc[0]["so_ho_so_genai_nam"] == 1
    assert msft_2024.iloc[0]["tong_ho_so_genai_23_26"] == 2


def test_nap_du_lieu_khu_trung_cik_sp500(tmp_path):
    thu_muc_raw = tmp_path / "raw"
    shutil.copytree(RAW_MAU, thu_muc_raw)
    tep = thu_muc_raw / "facts" / "CIK0001652044_GOOGL.json"
    tep.write_text(
        json.dumps(
            {
                "cik": 1652044,
                "entityName": "ALPHABET INC.",
                "facts": {
                    "us-gaap": {
                        "Revenues": {
                            "units": {
                                "USD": [
                                    {
                                        "start": "2023-01-01",
                                        "end": "2023-12-31",
                                        "val": 100,
                                        "fy": 2023,
                                        "fp": "FY",
                                        "form": "10-K",
                                        "filed": "2024-02-01",
                                    }
                                ]
                            }
                        }
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    df = nap_du_lieu(thu_muc_raw)

    googl = df[df["cik"] == "0001652044"]
    assert len(googl) == 1
    assert googl.iloc[0]["symbol"] == "GOOGL"
    assert googl.iloc[0]["ten_cong_ty"] == "Alphabet Inc. (Class A)"
    assert googl.iloc[0]["nhom_nganh"] == "Nền tảng số & Phần cứng"


def test_nap_du_lieu_tep_facts_json():
    df = nap_du_lieu(RAW_MAU / "facts" / "CIK0000789019_MSFT.json")

    assert list(df.columns) == NapSecFacts.COT_RA
    assert len(df) == 10
    assert (df["cik"] == "0000789019").all()
    assert set(df["symbol_tep"]) == {"MSFT"}
    assert df["start"].notna().all()


def test_nap_du_lieu_tep_efts_json():
    df = nap_du_lieu(RAW_MAU / "efts" / "CIK0001045810_NVDA.json")

    assert list(df.columns) == NapSecEfts.COT_RA
    assert (df["cik"] == "0001045810").all()
    dem_theo_nam = df.set_index("nam_nop")["so_ho_so_genai_nam"].to_dict()
    assert dem_theo_nam == {2023: 2, 2024: 1}


def test_nap_du_lieu_tep_sp500_csv():
    df = nap_du_lieu(RAW_MAU / "sp500_constituents.csv")

    assert list(df.columns) == NapSp500Csv.COT_RA
    assert len(df) == 5
    assert df["cik"].str.len().eq(10).all()
    assert df.loc[df["symbol"] == "GOOG", "cik"].iloc[0] == "0001652044"


def test_nap_du_lieu_duong_dan_khong_ton_tai(tmp_path):
    with pytest.raises(LoiDuLieuError, match="Khong tim thay duong dan"):
        nap_du_lieu(tmp_path / "khong_co")


def test_nap_du_lieu_dinh_dang_khong_ho_tro(tmp_path):
    tep = tmp_path / "du_lieu.txt"
    tep.write_text("abc", encoding="utf-8")

    with pytest.raises(LoiDuLieuError, match="Khong ho tro dinh dang"):
        nap_du_lieu(tep)


def test_nap_du_lieu_json_loi(tmp_path):
    tep = tmp_path / "loi.json"
    tep.write_text("{khong phai json", encoding="utf-8")

    with pytest.raises(LoiDuLieuError, match="JSON"):
        nap_du_lieu(tep)


def test_nap_du_lieu_csv_thieu_cot(tmp_path):
    tep = tmp_path / "sp500.csv"
    tep.write_text("Symbol,Security,CIK\nNVDA,Nvidia,1045810\n", encoding="utf-8")

    with pytest.raises(ThieuCotError, match="GICS Sector"):
        nap_du_lieu(tep)


def test_nap_du_lieu_thu_muc_thieu_nguon(tmp_path):
    with pytest.raises(LoiDuLieuError, match="facts"):
        nap_du_lieu(tmp_path)


def test_nap_du_lieu_facts_thu_muc_rong(tmp_path):
    thu_muc = tmp_path / "facts"
    thu_muc.mkdir()

    with pytest.raises(LoiDuLieuError, match="Khong tim thay tep JSON facts"):
        NapSecFacts(CAU_HINH).nap(thu_muc)


def test_nap_du_lieu_chuan_hoa_cik():
    assert NapSecFacts.chuan_hoa_cik(1045810) == "0001045810"
    assert NapSecFacts.chuan_hoa_cik(" 789019 ") == "0000789019"


@pytest.mark.parametrize("cik", [None, "abc", -1])
def test_nap_du_lieu_chuan_hoa_cik_khong_hop_le(cik):
    with pytest.raises(LoiDuLieuError, match="CIK"):
        NapSecFacts.chuan_hoa_cik(cik)


def _ghi_json(tmp_path, ten, noi_dung):
    tep = tmp_path / ten
    tep.write_text(json.dumps(noi_dung), encoding="utf-8")
    return tep


def _quan_sat(end, val=100):
    quan_sat = {
        "start": "2019-01-01",
        "val": val,
        "fy": 2020,
        "fp": "FY",
        "form": "10-K",
        "filed": "2020-02-01",
    }
    if end is not None:
        quan_sat["end"] = end
    return quan_sat


def test_nap_facts_dem_dong_bo_qua_ngoai_mien(tmp_path):
    """Quan sat truoc moc nam hop le hoac thieu end bi dem la bo qua."""
    tep = _ghi_json(
        tmp_path,
        "CIK0000000001_AAA.json",
        {
            "cik": 1,
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "units": {
                            "USD": [_quan_sat("2020-12-31"), _quan_sat("2015-12-31")]
                        }
                    },
                    "NetIncomeLoss": {"units": {"USD": [_quan_sat(None)]}},
                }
            },
        },
    )
    bo_nap = NapSecFacts(CAU_HINH)

    df = bo_nap.nap(tep)

    assert len(df) == 1
    assert bo_nap.so_dong_bo_qua == 2


def test_nap_efts_dem_dong_bo_qua(tmp_path):
    """Hit sai loai ho so, thieu ngay va trung adsh bi dem la bo qua."""
    tep = _ghi_json(
        tmp_path,
        "CIK0000000001_AAA.json",
        {
            "hits": {
                "hits": [
                    {
                        "_source": {
                            "form": "10-K",
                            "ciks": [1],
                            "file_date": "2024-03-01",
                            "adsh": "ADSH-1",
                        }
                    },
                    {
                        "_source": {
                            "form": "S-1",
                            "ciks": [1],
                            "file_date": "2024-03-02",
                            "adsh": "ADSH-2",
                        }
                    },
                    {
                        "_source": {
                            "form": "10-K",
                            "ciks": [1],
                            "file_date": "",
                            "adsh": "ADSH-3",
                        }
                    },
                    {
                        "_source": {
                            "form": "10-K",
                            "ciks": [1],
                            "file_date": "2024-04-01",
                            "adsh": "ADSH-1",
                        }
                    },
                ]
            }
        },
    )
    bo_nap = NapSecEfts(CAU_HINH)

    df = bo_nap.nap(tep)

    assert df.set_index("nam_nop")["so_ho_so_genai_nam"].to_dict() == {2024: 1}
    assert bo_nap.so_dong_bo_qua == 3


def test_nap_facts_tag_obj_sai_cau_truc(tmp_path):
    """tag_obj khong phai bang anh xa phai thanh LoiDuLieuError."""
    tep = _ghi_json(
        tmp_path,
        "CIK0000000001_AAA.json",
        {"cik": 1, "facts": {"us-gaap": {"Revenues": "khong phai dict"}}},
    )

    with pytest.raises(LoiDuLieuError):
        NapSecFacts(CAU_HINH).nap(tep)


def test_nap_facts_units_sai_cau_truc(tmp_path):
    """units khong phai bang anh xa phai thanh LoiDuLieuError."""
    tep = _ghi_json(
        tmp_path,
        "CIK0000000001_AAA.json",
        {
            "cik": 1,
            "facts": {"us-gaap": {"Revenues": {"units": ["USD"]}}},
        },
    )

    with pytest.raises(LoiDuLieuError):
        NapSecFacts(CAU_HINH).nap(tep)


def test_nap_efts_hit_sai_cau_truc(tmp_path):
    """Hit khong phai bang anh xa phai thanh LoiDuLieuError."""
    tep = _ghi_json(
        tmp_path,
        "CIK0000000001_AAA.json",
        {"hits": {"hits": ["khong phai dict"]}},
    )

    with pytest.raises(LoiDuLieuError):
        NapSecEfts(CAU_HINH).nap(tep)


def test_nap_efts_source_sai_cau_truc(tmp_path):
    """_source khong phai bang anh xa phai thanh LoiDuLieuError."""
    tep = _ghi_json(
        tmp_path,
        "CIK0000000001_AAA.json",
        {"hits": {"hits": [{"_source": "khong phai dict"}]}},
    )

    with pytest.raises(LoiDuLieuError):
        NapSecEfts(CAU_HINH).nap(tep)


def test_nap_du_lieu_uy_quyen_cho_tu_duong_dan(monkeypatch):
    """nap_du_lieu chi chon bo nap qua tu_duong_dan roi goi nap()."""
    sentinel = pd.DataFrame({"a": [1]})
    duong_dan_ghi: list = []

    class _BoNapGia:
        def nap(self, duong_dan):
            duong_dan_ghi.append(Path(duong_dan))
            return sentinel

    def _tu_duong_dan_gia(duong_dan):
        duong_dan_ghi.append(("chon", Path(duong_dan)))
        return _BoNapGia()

    monkeypatch.setattr(
        BoHopNhatNguon, "tu_duong_dan", _tu_duong_dan_gia, raising=False
    )
    tep = RAW_MAU / "facts" / "CIK0000789019_MSFT.json"

    ket_qua = nap_du_lieu(tep)

    assert ket_qua is sentinel
    assert duong_dan_ghi == [("chon", tep), tep]


def test_bo_hop_nhat_tu_duong_dan_thu_muc():
    """tu_duong_dan(thu muc) tra bo hop nhat co nap() va dem dong bo qua."""
    bo_hop = BoHopNhatNguon.tu_duong_dan(RAW_MAU)

    df = bo_hop.nap(RAW_MAU)

    assert list(df.columns) == COT_HOP_NHAT
    assert isinstance(bo_hop.so_dong_bo_qua, int)
    assert bo_hop.so_dong_bo_qua >= 1
