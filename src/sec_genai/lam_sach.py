from __future__ import annotations

from pathlib import Path

import pandas as pd

from sec_genai.cau_hinh import CauHinh
from sec_genai.lop_co_so import LoiDuLieuError, ThieuCotError

DUONG_DAN_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"

class BoLamSach:
    def __init__(self, cau_hinh: CauHinh) -> None:
        self._cau_hinh = cau_hinh
        self._bao_cao = dict[str, int] = {"gia tri thieu": 0, "ban ghi trung": 0, "kieu_sai": 0, "danh muc chuan hoa": 0}

    @property
    def bao_cao_gan_nhat(self) -> dict[str, int]:
        return dict(self._bao_cao)

    def __repr__(self) -> str:
        nam_tu = int(self._cau_hinh["nam_bat_dau"])
        nam_den = int(self._cau_hinh["nam_ket_thuc"])
        ky_min = int(self._cau_hinh["ky_ngay_toi_thieu"])
        ky_max = int(self._cau_hinh["ky_ngay_toi_da"])
        return f"BoLamSach(nam={nam_tu}..{nam_den}, ky={ky_min}..{ky_max})"

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        kq = df.copy()
        return kq

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        if df.empty:
            raise LoiDuLieuError("Bang du lieu dau vao rong")
        cot_bat_buoc = list(self._cau_hinh["cot_hop_nhat"])
        cot_thieu = [c for c in cot_bat_buoc if c not in df.columns]
        if cot_thieu:
            raise ThieuCotError(f"Thieu cot bat buoc: {", ".join(cot_thieu)}")
        if df["val"].isna().all():
            raise LoiDuLieuError("Cot gia tri 'val' toan gia tri thieu")
