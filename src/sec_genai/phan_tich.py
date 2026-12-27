"""Phân tích tỷ trọng đầu tư, hiệu quả tài chính và số hồ sơ đề cập GenAI."""

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieuError, ThieuCotError


class BoPhanTich:
    """Tính chỉ số tài chính theo năm và so sánh hai giai đoạn theo doanh nghiệp."""

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Đọc lược đồ bảng sạch và hai giai đoạn phân tích.

        Tham số:
            cau_hinh: Cấu hình dự án, mặc định đọc từ cau_hinh.yaml.

        Ngoại lệ:
            LoiCauHinhError: Khi cấu hình thiếu khóa bắt buộc.
        """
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
        """Cung cấp hai năm ở ranh giới giữa các giai đoạn.

        Trả về:
            Năm cuối kỳ trước và năm đầu kỳ sau.
        """
        return self._moc_truoc, self._moc_sau

    def __repr__(self) -> str:
        """Mô tả hai giai đoạn đang so sánh.

        Trả về:
            Chuỗi biểu diễn bộ phân tích để ghi nhật ký.
        """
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
        if not df["chi_tieu"].isin(self._chi_tieu).all():
            raise LoiDuLieuError("Có chi_tieu không thuộc cấu hình")

    def _chuyen_bang_rong(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuyển bảng dài thành một dòng cho mỗi doanh nghiệp và năm."""
        self._kiem_tra(df)
        khoa = ["cik", "nam_tai_chinh"]
        gia_tri = df.pivot(index=khoa, columns="chi_tieu", values="val")
        thong_tin = df.drop_duplicates(khoa).set_index(khoa).drop(columns=["chi_tieu", "val"])
        return thong_tin.join(gia_tri.reindex(columns=self._chi_tieu)).sort_index().reset_index()

    def tinh_chi_so_nam(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tính tỷ trọng và tăng trưởng doanh thu theo năm tài chính.

        Tham số:
            df: Bảng sạch dạng dài, mỗi chỉ tiêu có một dòng cho mỗi CIK và năm.

        Trả về:
            Một dòng mỗi CIK và năm. Tỷ lệ có mẫu số bằng 0 và tăng trưởng
            thiếu năm liền trước nhận NaN.

        Ngoại lệ:
            ThieuCotError: Khi thiếu cột của bảng sạch.
            LoiDuLieuError: Khi bảng rỗng, cột val toàn thiếu, khóa thiếu hoặc trùng,
                doanh nghiệp thiếu nhóm ngành hoặc chỉ tiêu ngoài cấu hình.
        """
        nam = self._chuyen_bang_rong(df)
        dt = nam["revenue"].replace(0, np.nan)
        for cot, chi_so in zip(["capex", "rd", "net_income"], self._chi_so):
            nam[chi_so] = nam[cot] / dt * 100
        nhom = nam.groupby("cik")
        dt_truoc = nhom["revenue"].shift().replace(0, np.nan)
        lien_tiep = nhom["nam_tai_chinh"].diff().eq(1)
        nam["tang_truong_dt_pct"] = ((nam["revenue"] / dt_truoc - 1) * 100).where(lien_tiep)
        return nam

    def tinh_thay_doi_doanh_nghiep(self, df_nam: pd.DataFrame) -> pd.DataFrame:
        """Tính chênh lệch trung bình kỳ sau trừ kỳ trước theo doanh nghiệp.

        Tham số:
            df_nam: Bảng chỉ số năm do tinh_chi_so_nam trả về.

        Trả về:
            Một dòng mỗi CIK với tổng hồ sơ và các chênh lệch theo điểm phần trăm.
            Chỉ số thiếu cả một giai đoạn có chênh lệch NaN.
        """
        tb = df_nam.groupby(["cik", "giai_doan"])[self._chi_so].mean()
        bang = tb.unstack().reindex(columns=pd.MultiIndex.from_product(
            [self._chi_so, [self._truoc, self._sau]]
        ))
        delta = bang.xs(self._sau, axis=1, level=1) - bang.xs(self._truoc, axis=1, level=1)
        cot = ["cik", "symbol", "nhom_nganh", *self._cot_genai]
        dn = df_nam[cot].drop_duplicates("cik")
        return dn.join(delta.add_prefix("delta_"), on="cik").reset_index(drop=True)

    def tong_hop_theo(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Thống kê các chỉ số tài chính theo nhóm.

        Tham số:
            df: Bảng sạch dạng dài.
            theo: Các cột dùng để nhóm bảng chỉ số năm.

        Trả về:
            Một dòng mỗi nhóm với trung bình, trung vị và độ lệch chuẩn mẫu.

        Ngoại lệ:
            ThieuCotError: Khi thiếu cột dữ liệu hoặc cột nhóm.
            LoiDuLieuError: Khi bảng sạch không hợp lệ hoặc danh sách nhóm rỗng.
        """
        nam = self.tinh_chi_so_nam(df)
        thieu = set(theo) - set(nam.columns)
        if thieu:
            raise ThieuCotError(f"Thiếu cột: {', '.join(sorted(thieu))}")
        if not theo:
            raise LoiDuLieuError("Cần ít nhất một cột để nhóm dữ liệu")
        bang = nam.groupby(theo)[self._chi_so].agg(["mean", "median", "std"])
        bang.columns = [f"{cot}_{phep_tinh}" for cot, phep_tinh in bang.columns]
        return bang.reset_index()

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Đối chiếu thay đổi chỉ số tài chính với số hồ sơ đề cập GenAI.

        Tham số:
            df: Bảng sạch dạng dài, có tổng hồ sơ theo doanh nghiệp.

        Trả về:
            Từ điển số liệu theo doanh nghiệp, ngành và các hệ số tương quan.
            Mỗi hệ số dùng các cặp có đủ dữ liệu và nhận None nếu không xác định.

        Ngoại lệ:
            ThieuCotError: Khi thiếu cột của bảng sạch.
            LoiDuLieuError: Khi bảng rỗng hoặc dữ liệu vi phạm điều kiện tính chỉ số năm.
        """
        dn = self.tinh_thay_doi_doanh_nghiep(self.tinh_chi_so_nam(df))
        ho_so = dn["tong_ho_so_genai_23_26"]
        capex_nganh = dn.groupby("nhom_nganh")["delta_capex_pct"].mean().dropna()
        capex_dn = dn.set_index("symbol")["delta_capex_pct"].dropna()
        ket_qua = {
            "nganh_tang_capex_manh_nhat": capex_nganh.idxmax() if not capex_nganh.empty else None,
            "dn_tang_capex_manh_nhat": capex_dn.idxmax() if not capex_dn.empty else None,
            "tong_ho_so_genai_2023_2026": int(ho_so.sum()),
            "dn_nhac_genai_nhieu_nhat": (
                dn.loc[ho_so.idxmax(), "symbol"] if ho_so.notna().any() else None
            ),
        }
        for ten in ("capex", "rd", "bien_ln"):
            trung_binh = dn[f"delta_{ten}_pct"].mean()
            ket_qua[f"delta_{ten}_tb_dpt"] = float(trung_binh) if pd.notna(trung_binh) else None

        for ten in ("capex", "rd"):
            # Lọc theo cặp trước khi xếp hạng để loại đúng doanh nghiệp thiếu chỉ số.
            cap = dn[["tong_ho_so_genai_23_26", f"delta_{ten}_pct"]].dropna()
            x, y = cap.iloc[:, 0], cap.iloc[:, 1]
            pearson = spearman = None
            if x.nunique() > 1 and y.nunique() > 1:
                pearson = float(x.corr(y))
                spearman = float(x.rank().corr(y.rank()))
            ket_qua[f"tuong_quan_pearson_{ten}"] = pearson
            ket_qua[f"tuong_quan_spearman_{ten}"] = spearman
        return ket_qua


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tổng hợp chỉ số năm theo các cột được chọn.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.
        theo: Danh sách tên cột nhóm trong bảng chỉ số năm.

    Trả về:
        Bảng trung bình, trung vị và độ lệch chuẩn mẫu của từng nhóm.

    Ngoại lệ:
        ThieuCotError: Khi thiếu cột bắt buộc hoặc cột nhóm.
        LoiDuLieuError: Khi bảng sạch không hợp lệ hoặc danh sách nhóm rỗng.
    """
    return BoPhanTich().tong_hop_theo(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tính các kết quả chính để ghi vào tệp tóm tắt.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.

    Trả về:
        Từ điển gồm mức thay đổi tài chính, tổng hồ sơ, thứ hạng và tương quan.

    Ngoại lệ:
        ThieuCotError: Khi bảng sạch thiếu cột bắt buộc.
        LoiDuLieuError: Khi bảng rỗng hoặc dữ liệu vi phạm điều kiện tính chỉ số năm.
    """
    return BoPhanTich().tra_loi(df)
