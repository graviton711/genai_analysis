"""Lam sach du lieu tai chinh SEC XBRL va thong ke 4 nhom khuyet tat."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from sec_genai.cau_hinh import CauHinh
from sec_genai.lop_co_so import LoiDuLieuError, ThieuCotError

DUONG_DAN_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"


class BoLamSach:
    """Bo lam sach du lieu hop nhat tho theo 5 buoc va ghi nhan thong ke.

    Tham so:
        cau_hinh: Doi tuong CauHinh chua tham so loc, anh xa va cot sach.

    Tra ve:
        The hien BoLamSach dung duoc bang `xu_ly` va thuoc tinh
        `bao_cao_gan_nhat` de lay bon chi so thong ke khuyet tat.

    Ngoai le:
        Khong phat sinh khi khoi tao; loi du lieu do `xu_ly` phat sinh.
    """

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Khoi tao bo lam sach voi doi tuong cau hinh dung chung.

        Tham so:
            cau_hinh: doi tuong CauHinh chua tham so loc, anh xa va danh
                sach cot; mac dinh doc cau_hinh.yaml o goc kho.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiCauHinhError: khi cau hinh mac dinh thieu khoa bat buoc.
        """
        if cau_hinh is None:
            cau_hinh = CauHinh.tu_yaml(DUONG_DAN_CAU_HINH)
        self._cau_hinh = cau_hinh
        self._bao_cao: dict[str, int] = {
            "gia_tri_thieu": 0,
            "ban_ghi_trung": 0,
            "kieu_sai": 0,
            "danh_muc_chuan_hoa": 0,
        }

    @property
    def bao_cao_gan_nhat(self) -> dict[str, int]:
        """Tra ban sao tu dien 4 chi so thong ke cua lan chay xu_ly() gan nhat.

        Tham so:
            Khong nhan tham so; thuoc tinh chi doc bao cao noi bo.

        Tra ve:
            Tu dien gom 4 khoa int: gia_tri_thieu, ban_ghi_trung,
            kieu_sai, danh_muc_chuan_hoa.

        Ngoai le:
            Khong phat sinh; bao cao luon co du 4 khoa tu khi khoi tao.
        """
        return dict(self._bao_cao)

    def tinh_thong_ke(
        self, truoc: pd.DataFrame, sau: pd.DataFrame
    ) -> dict[str, int]:
        """Tinh 4 chi so thong ke khuyet tat bang cach chay lai xu_ly(truoc).

        Tham so:
            truoc: DataFrame hop nhat tho truoc khi lam sach.
            sau: Bang ket qua tuong ung, chap nhan de tuong thich giao
                dien; khong dung truc tiep vi cac chi so phai dem ca
                nhung dong bi loai trong qua trinh lam sach.

        Tra ve:
            Tu dien 4 khoa int: gia_tri_thieu, ban_ghi_trung,
            kieu_sai, danh_muc_chuan_hoa; dong thoi cap nhat
            `bao_cao_gan_nhat`.

        Ngoai le:
            LoiDuLieuError: khi bang truoc rong hoac cot val toan thieu.
            ThieuCotError: khi bang truoc thieu cot bat buoc.
        """
        _ = sau
        self.xu_ly(truoc)
        return self.bao_cao_gan_nhat

    def __repr__(self) -> str:
        """Tra mo ta ngan tham so loc nam va do dai ky de ghi nhat ky.

        Tra ve:
            Chuoi dang "BoLamSach(nam=..., ky=...d)".
        """
        nam_tu = int(self._cau_hinh["nam_bat_dau"])
        nam_den = int(self._cau_hinh["nam_ket_thuc"])
        ky_min = int(self._cau_hinh["ky_ngay_toi_thieu"])
        ky_max = int(self._cau_hinh["ky_ngay_toi_da"])
        return f"BoLamSach(nam={nam_tu}..{nam_den}, ky={ky_min}..{ky_max}d)"

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chay du 5 buoc lam sach tren ban sao du lieu va cap nhat bao cao.

        Tham so:
            df: DataFrame du lieu hop nhat tho; khong bi thay doi sau khi goi.

        Tra ve:
            DataFrame sach gom dung cac cot trong `cot_sach` va chi so moi.

        Ngoai le:
            LoiDuLieuError: khi bang rong hoac cot 'val' toan gia tri thieu.
            ThieuCotError: khi bang thieu cot bat buoc trong `cot_hop_nhat`.
        """
        self._kiem_tra_dau_vao(df)
        kq = df.copy()

        so_thieu = int(kq[["start", "end", "val"]].isna().any(axis=1).sum())

        kq, so_kieu_sai = self._ep_kieu_va_loc_loi_ngay(kq)
        kq, so_chuan_hoa = self._chuan_hoa_va_anh_xa(kq)
        kq = self._loc_ky_va_gan_thoi_gian(kq)
        kq, so_trung = self._khu_trung(kq)

        self._bao_cao = {
            "gia_tri_thieu": so_thieu,
            "ban_ghi_trung": so_trung,
            "kieu_sai": so_kieu_sai,
            "danh_muc_chuan_hoa": so_chuan_hoa,
        }

        cot_sach = list(self._cau_hinh["cot_sach"])
        return kq[cot_sach].reset_index(drop=True)

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        """Kiem tra bang rong, thieu cot bat buoc va cot 'val' toan thieu.

        Tham so:
            df: DataFrame dau vao can kiem tra.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiDuLieuError: khi bang rong hoac cot 'val' toan NA.
            ThieuCotError: khi thieu mot hoac nhieu cot trong `cot_hop_nhat`.
        """
        if df.empty:
            raise LoiDuLieuError("Bang du lieu dau vao rong")
        cot_bat_buoc = list(self._cau_hinh["cot_hop_nhat"])
        cot_thieu = [c for c in cot_bat_buoc if c not in df.columns]
        if cot_thieu:
            raise ThieuCotError(f"Thieu cot bat buoc: {', '.join(cot_thieu)}")
        if df["val"].isna().all():
            raise LoiDuLieuError("Cot gia tri 'val' toan gia tri thieu")

    def _ep_kieu_va_loc_loi_ngay(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Ep kieu so cho 'val', ep ngay cho start/end/filed va loai ngay ngoai khoang.

        Tham so:
            df: ban sao DataFrame da qua kiem tra dau vao.

        Tra ve:
            Bo gom DataFrame sau khi loai ngay loi va so dong sai kieu/ngay.
        """
        nam_tu = int(self._cau_hinh["nam_hop_le_tu"])
        nam_den = int(self._cau_hinh["nam_hop_le_den"])

        val_goc = df["val"]
        val_so = pd.to_numeric(val_goc, errors="coerce")
        loi_so = val_goc.notna() & val_so.isna()

        start_goc, end_goc, filed_goc = df["start"], df["end"], df["filed"]
        start_dt = pd.to_datetime(start_goc, errors="coerce")
        end_dt = pd.to_datetime(end_goc, errors="coerce")
        filed_dt = pd.to_datetime(filed_goc, errors="coerce")
        loi_dinh_dang_ngay = (
            (start_goc.notna() & start_dt.isna())
            | (end_goc.notna() & end_dt.isna())
            | (filed_goc.notna() & filed_dt.isna())
        )

        ngay_ngoai_khoang = (
            (start_dt.notna() & ~start_dt.dt.year.between(nam_tu, nam_den))
            | (end_dt.notna() & ~end_dt.dt.year.between(nam_tu, nam_den))
        )

        so_kieu_sai = int((loi_so | loi_dinh_dang_ngay | ngay_ngoai_khoang).sum())

        df["val"] = val_so
        df["start"] = start_dt
        df["end"] = end_dt
        df["filed"] = filed_dt

        df_loc = df.loc[~ngay_ngoai_khoang].copy()
        return df_loc, so_kieu_sai

    def _chuan_hoa_va_anh_xa(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Chuan hoa don vi 'unit' ve chu thuong va anh xa tag XBRL sang chi tieu chuan.

        Tham so:
            df: DataFrame sau buoc ep kieu va loc loi ngay.

        Tra ve:
            Bo gom DataFrame da loc don vi/tag hop le va so dong da chuan hoa unit.
        """
        unit_goc = df["unit"]
        unit_chuan = unit_goc.astype("string").str.strip().str.lower()
        so_chuan_hoa = int((unit_goc.notna() & (unit_goc.astype("string") != unit_chuan)).sum())
        df["unit"] = unit_chuan

        don_vi_hop_le = [str(u).strip().lower() for u in self._cau_hinh["don_vi_hop_le"]]
        df = df.loc[df["unit"].isin(don_vi_hop_le)].copy()

        bang_chi_tieu: dict[str, str] = {}
        bang_uu_tien: dict[str, int] = {}
        for chi_tieu, ds_tag in self._cau_hinh.anh_xa_tag.items():
            for thu_tu, ten_tag in enumerate(ds_tag):
                bang_chi_tieu[ten_tag] = chi_tieu
                bang_uu_tien[ten_tag] = thu_tu

        tag_sach = df["tag"].astype("string").str.strip()
        df["chi_tieu"] = tag_sach.map(bang_chi_tieu)
        df["uu_tien"] = tag_sach.map(bang_uu_tien)
        df = df.loc[df["chi_tieu"].notna()].copy()

        return df, so_chuan_hoa

    def _loc_ky_va_gan_thoi_gian(self, df: pd.DataFrame) -> pd.DataFrame:
        """Loai dong thieu, loc form 10-K va do dai ky hop le, gan nam tai chinh va giai doan.

        Tham so:
            df: DataFrame sau buoc chuan hoa don vi va anh xa tag.

        Tra ve:
            DataFrame da co cot 'nam_tai_chinh' va 'giai_doan' trong khoang nam cau hinh.
        """
        df = df.dropna(subset=["start", "end", "val"]).copy()

        form_hop_le = str(self._cau_hinh["form_hop_le"]).strip()
        df = df.loc[df["form"].astype("string").str.strip() == form_hop_le].copy()

        ky_min = int(self._cau_hinh["ky_ngay_toi_thieu"])
        ky_max = int(self._cau_hinh["ky_ngay_toi_da"])
        so_ngay = (df["end"] - df["start"]).dt.days
        df = df.loc[so_ngay.between(ky_min, ky_max)].copy()

        ngay_giua_ky = df["start"] + (df["end"] - df["start"]) / 2
        df["nam_tai_chinh"] = ngay_giua_ky.dt.year.astype("int")
        nam_tu = int(self._cau_hinh["nam_bat_dau"])
        nam_den = int(self._cau_hinh["nam_ket_thuc"])
        df = df.loc[df["nam_tai_chinh"].between(nam_tu, nam_den)].copy()

        moc = list(self._cau_hinh["moc_chia_giai_doan"])
        nhan_gd = list(self._cau_hinh["giai_doan"])
        df["giai_doan"] = df["nam_tai_chinh"].apply(
            lambda nam: nhan_gd[0] if nam <= int(moc[0]) else nhan_gd[1]
        )
        return df

    def _khu_trung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Khu trung theo (cik, chi_tieu, nam_tai_chinh), uu tien filed som nhat roi thu tu tag.

        Tham so:
            df: DataFrame da gan nam tai chinh va do uu tien tag.

        Tra ve:
            Bo gom DataFrame sau khu trung va so ban ghi trung da bi loai.
        """
        truoc = len(df)
        df = df.sort_values(
            by=["cik", "chi_tieu", "nam_tai_chinh", "filed", "uu_tien"],
            ascending=[True, True, True, True, True],
            na_position="last",
        )

        df = df.drop_duplicates(subset=["cik", "chi_tieu", "nam_tai_chinh"], keep="first")

        so_trung = int(truoc - len(df))
        return df, so_trung


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Ham vo mong lam sach DataFrame tho bang cau hinh mac dinh; khong ghi tep.

    Tham so:
        df: DataFrame du lieu hop nhat tho; khong bi thay doi sau khi goi.

    Tra ve:
        DataFrame sach gom cac cot trong `cot_sach`.

    Ngoai le:
        LoiDuLieuError: khi bang rong hoac cot 'val' toan thieu.
        ThieuCotError: khi bang thieu cot bat buoc.
    """
    cau_hinh = CauHinh.tu_yaml(DUONG_DAN_CAU_HINH)
    return BoLamSach(cau_hinh).xu_ly(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Ham vo mong tra tu dien 4 chi so thong ke khuyet tat cua qua trinh lam sach.

    Tham so:
        truoc: DataFrame du lieu hop nhat tho truoc khi lam sach.
        sau: Bang ket qua tuong ung, duoc chap nhan de tuong thich giao
            dien theo yeu cau. Tham so nay khong duoc dung truc tiep: cac
            chi so duoc tinh lai bang cach chay lai BoLamSach(truoc).xu_ly()
            de dem ca nhung dong bi loai trong qua trinh lam sach.

    Tra ve:
        Tu dien 4 khoa int: gia_tri_thieu, ban_ghi_trung,
        kieu_sai, danh_muc_chuan_hoa.

    Ngoai le:
        LoiDuLieuError: khi bang truoc rong hoac cot val toan gia tri thieu.
        ThieuCotError: khi bang truoc thieu cot bat buoc.
    """
    bo = BoLamSach()
    return bo.tinh_thong_ke(truoc, sau)