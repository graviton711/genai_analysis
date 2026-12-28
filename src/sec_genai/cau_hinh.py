"""Doc va kiem tra cau hinh dung chung cho pipeline sec_genai."""

from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import LoiCauHinhError


class CauHinh:
    """Chua toan bo tham so doc tu cau_hinh.yaml.

    Tham so:
        du_lieu: tu dien chua toan bo khoa cau hinh, do `tu_yaml` kiem tra
            truoc khi truyen vao ham khoi tao.

    Tra ve:
        The hien CauHinh cho phep truy cap tham so bang `__getitem__`
        va so sanh theo noi dung bang `__eq__`.

    Ngoai le:
        LoiCauHinhError: khi tep cau hinh thieu, YAML sai hoac thieu khoa
            bat buoc trong luc doc bang `tu_yaml`.
    """

    _KHOA_BAT_BUOC = (
        "duong_dan", "seed", "nam_bat_dau", "nam_ket_thuc",
        "nam_hop_le_tu", "nam_hop_le_den", "moc_chia_giai_doan",
        "giai_doan", "form_hop_le", "ky_ngay_toi_thieu", "ky_ngay_toi_da",
        "don_vi_chuan", "don_vi_hop_le", "dpi_bieu_do", "chi_tieu_chuan",
        "cot_hop_nhat", "cot_sach", "anh_xa_tag", "anh_xa_nhom_nganh",
        "cum_tu_genai", "loai_hoso_genai",
        "nguong_so_dn_tuong_quan_nganh", "so_dn_hang_dau_do_ben_vung",
        "so_nam_toi_thieu_trung_binh", "ten_hinh", "ten_bang",
    )

    def __init__(self, du_lieu: dict[str, Any]) -> None:
        """Luu noi dung cau hinh da kiem tra.

        Tham so:
            du_lieu: tu dien chua toan bo khoa cau hinh.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            Khong phat sinh; viec kiem tra khoa bat buoc do `tu_yaml` dam nhan.
        """
        self._du_lieu = du_lieu

    @classmethod
    def tu_yaml(cls, duong_dan: str | Path) -> "CauHinh":
        """Doc YAML, kiem tra khoa bat buoc va tra doi tuong CauHinh.

        Tham so:
            duong_dan: duong dan toi cau_hinh.yaml.

        Tra ve:
            Doi tuong CauHinh chua noi dung cau hinh.

        Ngoai le:
            LoiCauHinhError: tep thieu, YAML sai hoac thieu khoa.
        """
        duong_dan = Path(duong_dan)
        if not duong_dan.is_file():
            raise LoiCauHinhError(f"Khong tim thay tep cau hinh: {duong_dan}")
        try:
            du_lieu = yaml.safe_load(duong_dan.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise LoiCauHinhError(f"YAML khong hop le: {duong_dan}") from exc
        except (OSError, UnicodeDecodeError) as exc:
            raise LoiCauHinhError(f"Khong doc duoc tep cau hinh: {duong_dan}") from exc
        if not isinstance(du_lieu, dict):
            raise LoiCauHinhError(f"Cau hinh phai la bang anh xa: {duong_dan}")
        thieu = [khoa for khoa in cls._KHOA_BAT_BUOC if khoa not in du_lieu]
        if thieu:
            raise LoiCauHinhError(f"Thieu khoa: {', '.join(thieu)}")
        return cls(du_lieu)

    @property
    def anh_xa_tag(self) -> dict[str, list[str]]:
        """Tra ban sao bang anh xa 4 chi tieu sang tag XBRL.

        Tham so:
            Khong nhan tham so; thuoc tinh chi doc cau hinh da luu.

        Tra ve:
            Tu dien moi, moi gia tri la mot danh sach tag moi.

        Ngoai le:
            Khong phat sinh khi cau hinh hop le; khoa 'anh_xa_tag' da
            duoc kiem tra bat buoc trong `tu_yaml`.
        """
        return {khoa: list(gia_tri) for khoa, gia_tri in self._du_lieu["anh_xa_tag"].items()}

    @property
    def seed(self) -> int:
        """Tra seed co dinh lay tu cau hinh.

        Tham so:
            Khong nhan tham so; thuoc tinh chi doc cau hinh da luu.

        Tra ve:
            Gia tri seed kieu int.

        Ngoai le:
            Khong phat sinh khi cau hinh hop le; khoa 'seed' da duoc
            kiem tra bat buoc trong `tu_yaml`.
        """
        return int(self._du_lieu["seed"])

    def __getitem__(self, khoa: str) -> object:
        """Tra tham so theo ten khoa.

        Tham so:
            khoa: ten khoa can lay.

        Tra ve:
            Gia tri cua khoa.

        Ngoai le:
            LoiCauHinhError: khi khoa khong ton tai.
        """
        if khoa not in self._du_lieu:
            raise LoiCauHinhError(f"Khong co khoa '{khoa}' trong cau hinh")
        return self._du_lieu[khoa]

    def __eq__(self, other: object) -> bool:
        """So sanh hai doi tuong CauHinh theo noi dung.

        Tham so:
            other: doi tuong can so sanh voi the hien hien tai.

        Tra ve:
            True neu doi tuong kia cung la CauHinh va co cung noi dung;
            False trong moi truong hop con lai.
        """
        if not isinstance(other, CauHinh):
            return False
        return self._du_lieu == other._du_lieu

    def __repr__(self) -> str:
        """Tra mo ta ngan de ghi nhat ky.

        Tra ve:
            Chuoi dang "CauHinh(seed=..., nam=...)".
        """
        return (
            f"CauHinh(seed={self.seed}, "
            f"nam={self['nam_bat_dau']}..{self['nam_ket_thuc']})"
        )
