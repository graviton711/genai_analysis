import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieuError, ThieuCotError


class BoPhanTich:
    """Tính toán và tổng hợp các chỉ số tài chính"""

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Khởi tạo cấu hình"""
        if cau_hinh is None:
            cau_hinh = CauHinh.tu_yaml("cau_hinh.yaml")
        self._cau_hinh = cau_hinh
        self._moc_chia_giai_doan = cau_hinh["moc_chia_giai_doan"]
        self._nam_dau = cau_hinh["nam_bat_dau"]
        self._nam_cuoi = cau_hinh["nam_ket_thuc"]
        self._moc_truoc, self._moc_sau = cau_hinh["moc_chia_giai_doan"]
        self._truoc, self._sau = cau_hinh["giai_doan"]
        self._chi_tieu = cau_hinh["chi_tieu_chuan"]
        self._cot_sach = cau_hinh["cot_sach"]
        self._chi_so = ["capex_pct", "rd_pct", "bien_ln_pct", "tang_truong_dt_pct"]
        self._cot_genai = ["tong_ho_so_genai_23_26"]

    @property
    def moc_chia_giai_doan(self) -> tuple[int, int]:
        """Trả về mốc kết thúc giai đoạn trước và mốc bắt đầu giai đoạn sau"""
        return self._moc_truoc, self._moc_sau

    def __repr__(self) -> str:
        """Trả về chuỗi ngắn để ghi log"""
        return f"BoPhanTich(moc={self._truoc} vs {self._sau})"

    def _kiem_tra(self, df: pd.DataFrame) -> None:
        """Kiểm tra bảng dài: thiếu cột, thiếu khóa, trùng khóa, sai chỉ tiêu."""
        thieu = set(self._cot_sach) - set(df.columns)
        if df.empty:
            raise LoiDuLieuError("Bảng dữ liệu sạch rỗng")
        if thieu:
            raise ThieuCotError(f"Thiếu cột: {', '.join(sorted(thieu))}")
        if df["val"].isna().all():
            raise LoiDuLieuError("Cột val toàn giá trị thiếu")
        khoa = ["cik", "nam_tai_chinh", "chi_tieu"]
        if df[khoa].isna().any().any():
            raise LoiDuLieuError("Khóa cik/năm/chỉ tiêu có giá trị thiếu")
        if df.duplicated(khoa).any():
            raise LoiDuLieuError("Trùng khóa cik, nam_tai_chinh, chi_tieu")
        if df["nhom_nganh"].isna().any():
            raise LoiDuLieuError("Có doanh nghiệp chưa có nhom_nganh")
        if not df["chi_tieu"].isin(self.chi_tieu).all():
            raise LoiDuLieuError("Có chi_tieu không thuộc cấu hình")