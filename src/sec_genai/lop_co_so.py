"""Ngoai le va lop co so dung chung cho pipeline sec_genai."""

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuAnError(Exception):
    """Ngoai le goc cua toan du an."""


class LoiCauHinhError(LoiDuAnError):
    """Loi khi tep cau hinh thieu hoac sai khoa."""


class ThieuCotError(LoiDuAnError):
    """Loi khi DataFrame thieu cot bat buoc."""


class LoiDuLieuError(LoiDuAnError):
    """Loi khi duong dan thieu, bang rong hoac cot toan thieu."""


class BoNapDuLieu(ABC):
    """Giao dien dung chung cho moi bo nap du lieu."""

    @abstractmethod
    def nap(self, duong_dan: Path) -> pd.DataFrame:
        """Doc nguon du lieu thanh bang.

        Tham so:
            duong_dan: duong dan toi tep hoac thu muc nguon.

        Tra ve:
            Bang du lieu da doc tu nguon.
        """

        ...

    def kiem_tra_duong_dan(self, duong_dan: Path) -> None:
        """Kiem tra tep hoac thu muc co ton tai.

        Tham so:
            duong_dan: duong dan can kiem tra.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiDuLieuError: khi duong dan khong ton tai.
        """
        if not Path(duong_dan).exists():
            raise LoiDuLieuError(f"Khong tim thay duong dan: {duong_dan}")

    def kiem_tra_cot(self, df: pd.DataFrame, cot_can: list[str], ten_nguon: str) -> None:
        """Kiem tra bang co du cac cot bat buoc.

        Tham so:
            df: bang du lieu can kiem tra.
            cot_can: danh sach ten cot bat buoc.
            ten_nguon: ten nguon du lieu de ghi vao thong bao loi.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            ThieuCotError: khi thieu mot hoac nhieu cot bat buoc.
        """
        thieu = [cot for cot in cot_can if cot not in df.columns]
        if thieu:
            raise ThieuCotError(f"{ten_nguon} thieu cot: {', '.join(thieu)}")

    def __repr__(self) -> str:
        """Tra ten lop de ghi nhat ky.

        Tra ve:
            Chuoi mo ta dang "TenLop()".
        """
        return f"{type(self).__name__}()"
