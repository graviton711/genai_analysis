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
        self._moc_truoc, self._moc_sau = cau_hinh["moc_chia_giai_doan"]
        self._truoc, self._sau = cau_hinh["giai_doan"]
        self._chi_tieu = cau_hinh["chi_tieu_chuan"]
        self._cot_sach = cau_hinh["cot_sach"]
        self._chi_so = ["capex_pct", "rd_pct", "bien_ln_pct", "tang_truong_dt_pct"]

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
        for cot in khoa:
            if df[cot].isna().any():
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
        # Mỗi dòng của bảng mới ứng với một doanh nghiệp trong một năm.
        thong_tin = df.drop(columns=["chi_tieu", "val"])
        thong_tin = thong_tin.drop_duplicates(khoa)
        thong_tin = thong_tin.set_index(khoa).sort_index()

        # Chuyển các chỉ tiêu thành cột. Nếu thiếu cả cột, giữ giá trị NaN.
        gia_tri = df.pivot(index=khoa, columns="chi_tieu", values="val")
        for ten in self._chi_tieu:
            if ten in gia_tri.columns:
                thong_tin[ten] = gia_tri[ten]
            else:
                thong_tin[ten] = np.nan
        return thong_tin.reset_index()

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
        # Doanh thu bằng 0 khiến tỷ lệ không xác định.
        doanh_thu = nam["revenue"].replace(0, np.nan)
        nam["capex_pct"] = nam["capex"] / doanh_thu * 100
        nam["rd_pct"] = nam["rd"] / doanh_thu * 100
        nam["bien_ln_pct"] = nam["net_income"] / doanh_thu * 100

        # Bảng đã xếp theo CIK và năm. Dòng trước có thể cách hơn một năm.
        nhom = nam.groupby("cik")
        doanh_thu_truoc = nhom["revenue"].shift(1)
        doanh_thu_truoc = doanh_thu_truoc.replace(0, np.nan)
        nam_truoc = nhom["nam_tai_chinh"].shift(1)
        khoang_cach = nam["nam_tai_chinh"] - nam_truoc
        tang_truong = (nam["revenue"] / doanh_thu_truoc - 1) * 100
        nam["tang_truong_dt_pct"] = tang_truong
        nam.loc[khoang_cach != 1, "tang_truong_dt_pct"] = np.nan
        return nam

    def tinh_thay_doi_doanh_nghiep(self, df_nam: pd.DataFrame) -> pd.DataFrame:
        """Tính chênh lệch trung bình kỳ sau trừ kỳ trước theo doanh nghiệp.

        Tham số:
            df_nam: Bảng chỉ số năm do tinh_chi_so_nam trả về.

        Trả về:
            Một dòng mỗi CIK với tổng hồ sơ và các chênh lệch theo điểm phần trăm.
            Chỉ số thiếu cả một giai đoạn có chênh lệch NaN.
        """
        # Tính trung bình theo doanh nghiệp và giai đoạn trước khi tách hai kỳ.
        nhom = df_nam.groupby(["cik", "giai_doan"])
        trung_binh = nhom[self._chi_so].mean().reset_index()
        truoc = trung_binh[trung_binh["giai_doan"] == self._truoc]
        sau = trung_binh[trung_binh["giai_doan"] == self._sau]
        tb_truoc = truoc.set_index("cik")
        tb_sau = sau.set_index("cik")

        # Tổng hồ sơ lặp lại ở mỗi năm nên chỉ lấy một lần cho mỗi CIK.
        cot = ["cik", "symbol", "nhom_nganh", "tong_ho_so_genai_23_26"]
        dn = df_nam[cot].drop_duplicates("cik").set_index("cik")
        for chi_so in self._chi_so:
            dn["delta_" + chi_so] = tb_sau[chi_so] - tb_truoc[chi_so]
        return dn.reset_index()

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
        nhom = nam.groupby(theo)
        bang = pd.DataFrame()
        for chi_so in self._chi_so:
            gia_tri = nhom[chi_so]
            bang[chi_so + "_mean"] = gia_tri.mean()
            bang[chi_so + "_median"] = gia_tri.median()
            bang[chi_so + "_std"] = gia_tri.std()
        return bang.reset_index()

    def _thong_ke_ho_so_nganh(self, dn: pd.DataFrame) -> dict[str, object]:
        """So sánh số hồ sơ bình quân mỗi doanh nghiệp giữa các nhóm ngành."""
        theo_nganh = {}
        binh_quan = {}
        for nganh, nhom in dn.groupby("nhom_nganh"):
            ho_so = nhom["tong_ho_so_genai_23_26"].dropna()
            trung_binh = None
            if len(ho_so) > 0:
                trung_binh = float(ho_so.mean())
                binh_quan[nganh] = trung_binh
            theo_nganh[nganh] = {
                "so_dn_co_du_lieu": len(ho_so),
                "tong_ho_so": int(ho_so.sum()),
                "ho_so_trung_binh_moi_dn": trung_binh,
            }

        cao_nhat = None
        thap_nhat = None
        ty_so = None
        if binh_quan:
            muc_tb = pd.Series(binh_quan)
            cao_nhat = muc_tb.idxmax()
            thap_nhat = muc_tb.idxmin()
            if len(muc_tb) >= 2 and muc_tb.min() > 0:
                ty_so = float(muc_tb.max() / muc_tb.min())

        return {
            "theo_nganh": theo_nganh,
            "nganh_cao_nhat": cao_nhat,
            "nganh_thap_nhat": thap_nhat,
            "ty_so_cao_nhat_tren_thap_nhat": ty_so,
        }

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Đối chiếu thay đổi chỉ số tài chính với số hồ sơ đề cập GenAI.

        Tham số:
            df: Bảng sạch dạng dài, có tổng hồ sơ theo doanh nghiệp.

        Trả về:
            Từ điển số liệu theo doanh nghiệp, ngành và các hệ số tương quan.
            Chọn doanh nghiệp theo độ lớn thay đổi, giữ dấu theo điểm phần trăm.
            Tỷ số hồ sơ dùng trung bình mỗi doanh nghiệp, nhận None nếu mẫu số bằng 0.
            Mỗi hệ số dùng các cặp có đủ dữ liệu và nhận None nếu không xác định.

        Ngoại lệ:
            ThieuCotError: Khi thiếu cột của bảng sạch.
            LoiDuLieuError: Khi bảng rỗng hoặc dữ liệu vi phạm điều kiện tính chỉ số năm.
        """
        nam = self.tinh_chi_so_nam(df)
        dn = self.tinh_thay_doi_doanh_nghiep(nam)
        ho_so = dn["tong_ho_so_genai_23_26"]
        capex_nganh = dn.groupby("nhom_nganh")["delta_capex_pct"].mean().dropna()
        capex_dn = dn.set_index("symbol")["delta_capex_pct"].dropna()
        ket_qua = {
            "nganh_tang_capex_manh_nhat": None,
            "dn_tang_capex_manh_nhat": None,
            "tong_ho_so_genai_2023_2026": int(ho_so.sum()),
            "dn_nhac_genai_nhieu_nhat": None,
        }
        if not capex_nganh.empty:
            ket_qua["nganh_tang_capex_manh_nhat"] = capex_nganh.idxmax()
        if not capex_dn.empty:
            ket_qua["dn_tang_capex_manh_nhat"] = capex_dn.idxmax()
        if ho_so.notna().any():
            vi_tri = ho_so.idxmax()
            ket_qua["dn_nhac_genai_nhieu_nhat"] = dn.loc[vi_tri, "symbol"]

        # Xét cả tăng và giảm. Giữ dấu ban đầu để biết chiều thay đổi.
        thay_doi_manh_nhat = {}
        for ten in ("capex", "rd", "bien_ln"):
            thay_doi = dn[f"delta_{ten}_pct"].dropna()
            thay_doi_manh_nhat[ten] = None
            if not thay_doi.empty:
                vi_tri = thay_doi.abs().idxmax()
                thay_doi_manh_nhat[ten] = {
                    "symbol": dn.loc[vi_tri, "symbol"],
                    "thay_doi_dpt": float(thay_doi.loc[vi_tri]),
                }

            trung_binh = thay_doi.mean()
            if pd.isna(trung_binh):
                ket_qua[f"delta_{ten}_tb_dpt"] = None
            else:
                ket_qua[f"delta_{ten}_tb_dpt"] = float(trung_binh)

        ket_qua["dn_thay_doi_manh_nhat"] = thay_doi_manh_nhat
        ket_qua["ho_so_genai_theo_nganh"] = self._thong_ke_ho_so_nganh(dn)

        for ten in ("capex", "rd"):
            cot_thay_doi = f"delta_{ten}_pct"
            so_dn, pearson, spearman = self._tinh_tuong_quan(dn, cot_thay_doi)
            ket_qua[f"so_dn_tuong_quan_{ten}"] = so_dn
            ket_qua[f"tuong_quan_pearson_{ten}"] = pearson
            ket_qua[f"tuong_quan_spearman_{ten}"] = spearman
        return ket_qua

    def _tinh_tuong_quan(
        self, dn: pd.DataFrame, cot_thay_doi: str
    ) -> tuple[int, float | None, float | None]:
        """Tính cỡ mẫu, Pearson và Spearman cho một chỉ số đầu tư."""
        # Chỉ so sánh các doanh nghiệp có cả số hồ sơ và mức thay đổi.
        cap = dn[["tong_ho_so_genai_23_26", cot_thay_doi]].dropna()
        ho_so = cap["tong_ho_so_genai_23_26"]
        thay_doi = cap[cot_thay_doi]

        # Nếu một cột chỉ có một giá trị thì tương quan không xác định.
        if ho_so.nunique() < 2 or thay_doi.nunique() < 2:
            return len(cap), None, None

        pearson = ho_so.corr(thay_doi)
        # Spearman là tương quan Pearson giữa hai dãy thứ hạng.
        hang_ho_so = ho_so.rank()
        hang_thay_doi = thay_doi.rank()
        spearman = hang_ho_so.corr(hang_thay_doi)
        return len(cap), float(pearson), float(spearman)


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
