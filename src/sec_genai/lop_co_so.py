"""Ngoai le va lop co so dung chung cho pipeline sec_genai."""

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuAnError(Exception):
    """Ngoai le goc cua toan du an.

    Tham so:
        args: Thong diep loi duoc truyen nhu cac lop con cua Exception.

    Tra ve:
        The hien ngoai le mang thong diep da cho boi noi phat sinh loi.

    Ngoai le:
        Khong phat sinh khi dinh nghia lop; the hien nay duoc phat sinh o
        noi kiem tra that bai va bat o lop ngoai cung cua chuong trinh.
    """


class LoiCauHinhError(LoiDuAnError):
    """Loi khi tep cau hinh thieu hoac sai khoa.

    Tham so:
        args: Thong diep mo ta tep hoac khoa cau hinh gap van de.

    Tra ve:
        The hien LoiCauHinhError ghi nhan cau hinh khong hop le.

    Ngoai le:
        Khong phat sinh khi dinh nghia lop; the hien nay duoc phat sinh
        khi doc hoac kiem tra cau hinh khong dat.
    """


class ThieuCotError(LoiDuAnError):
    """Loi khi DataFrame thieu cot bat buoc.

    Tham so:
        args: Thong diep neu ro cot bi thieu hoac nguon du lieu.

    Tra ve:
        The hien ThieuCotError bao hieu khong du cot de xu ly tiep.

    Ngoai le:
        Khong phat sinh khi dinh nghia lop; the hien nay duoc phat sinh
        khi mot cot bat buoc vang mat khoi bang dau vao.
    """


class LoiDuLieuError(LoiDuAnError):
    """Loi khi duong dan thieu, bang rong hoac cot toan thieu.

    Tham so:
        args: Thong diep mo ta duong dan hoac dieu kien du lieu vi pham.

    Tra ve:
        The hien LoiDuLieuError bao hieu du lieu khong hop le de chay.

    Ngoai le:
        Khong phat sinh khi dinh nghia lop; the hien nay duoc phat sinh
        khi du lieu dau vao rong, sai khoa hoac sai dinh dang.
    """


class BoNapDuLieu(ABC):
    """Giao dien dung chung cho moi bo nap du lieu.

    Tham so:
        Khong co tham so khoi tao rieng; lop con tu luu cau hinh can dung.

    Tra ve:
        The hien cua lop con trien khai `nap` de doc nguon thanh bang.

    Ngoai le:
        LoiDuLieuError: khi duong dan khong ton tai, do lop con phat sinh.
        ThieuCotError: khi nguon doc duoc thieu cot bat buoc.
    """

    @abstractmethod
    def nap(self, duong_dan: Path) -> pd.DataFrame:
        """Doc nguon du lieu thanh bang.

        Tham so:
            duong_dan: duong dan toi tep hoac thu muc nguon.

        Tra ve:
            Bang du lieu da doc tu nguon.

        Ngoai le:
            LoiDuLieuError: khi duong dan khong ton tai hoac dinh dang sai.
            ThieuCotError: khi nguon thieu cot bat buoc.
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
