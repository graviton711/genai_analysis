"""Goi sec_genai: nap, lam sach, phan tich va ve bieu do du lieu SEC."""

from importlib import import_module
from typing import Any

__all__ = [
    "nap_du_lieu",
    "lam_sach",
    "thong_ke_lam_sach",
    "tong_hop",
    "tra_loi_cau_hoi",
    "ve_bieu_do",
]

_NOI_DUNG_XUAT: dict[str, str] = {
    "nap_du_lieu": ".nap",
    "lam_sach": ".lam_sach",
    "thong_ke_lam_sach": ".lam_sach",
    "tong_hop": ".phan_tich",
    "tra_loi_cau_hoi": ".phan_tich",
    "ve_bieu_do": ".bieu_do",
}


def __getattr__(ten: str) -> Any:
    """Nap ham cong khai tu mo dun tuong ung khi duoc truy cap.

    Tham so:
        ten: ten ham cong khai trong __all__.

    Tra ve:
        Ham tuong ung tu mo dun cai dat.

    Ngoai le:
        AttributeError: khi ten khong nam trong danh sach ham cong khai.
    """
    if ten not in _NOI_DUNG_XUAT:
        raise AttributeError(f"module {__name__!r} has no attribute {ten!r}")
    mo_dun = import_module(_NOI_DUNG_XUAT[ten], __name__)
    ham = getattr(mo_dun, ten)
    globals()[ten] = ham
    return ham
