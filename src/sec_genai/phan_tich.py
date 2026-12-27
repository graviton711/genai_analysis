"""Phân tích tỷ trọng đầu tư, hiệu quả tài chính và số hồ sơ đề cập GenAI."""

from pathlib import Path

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieuError, ThieuCotError

DUONG_DAN_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"


class BoPhanTich:
    """Tính chỉ số tài chính theo năm và so sánh hai giai đoạn theo doanh nghiệp."""

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Đọc lược đồ bảng sạch và hai giai đoạn phân tích.

        Tham số:
            cau_hinh: Cấu hình dự án, mặc định đọc cau_hinh.yaml ở gốc kho
                theo vị trí tệp này, không phụ thuộc thư mục làm việc.

        Ngoại lệ:
            LoiCauHinhError: Khi cấu hình thiếu khóa bắt buộc.
        """
        if cau_hinh is None:
            cau_hinh = CauHinh.tu_yaml(DUONG_DAN_CAU_HINH)
        self._nam_dau = cau_hinh["nam_bat_dau"]
        self._nam_cuoi = cau_hinh["nam_ket_thuc"]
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

    def _kiem_tra_cot(self, df: pd.DataFrame) -> None:
        """Kiểm tra bảng rỗng và tên cột trước khi đọc giá trị."""
        thieu = set(self._cot_sach) - set(df.columns)
        if df.empty:
            raise LoiDuLieuError("Bảng dữ liệu sạch rỗng")
        if thieu:
            raise ThieuCotError(f"Thiếu cột: {', '.join(sorted(thieu))}")

    def _kiem_tra(self, df: pd.DataFrame) -> None:
        """Kiểm tra khóa và các giá trị dùng để tính thống kê."""
        if df["val"].isna().all():
            raise LoiDuLieuError("Cột val toàn giá trị thiếu")
        khoa = ["cik", "nam_tai_chinh", "chi_tieu"]
        for cot in khoa:
            if df[cot].isna().any():
                raise LoiDuLieuError("Khóa cik/năm/chỉ tiêu có giá trị thiếu")
        if df.duplicated(khoa).any():
            raise LoiDuLieuError("Trùng khóa cik, nam_tai_chinh, chi_tieu")
        if df["symbol"].isna().any():
            raise LoiDuLieuError("Thiếu mã cổ phiếu symbol")
        if df["nhom_nganh"].isna().any():
            raise LoiDuLieuError("Có doanh nghiệp chưa có nhom_nganh")
        if not df["chi_tieu"].isin(self._chi_tieu).all():
            raise LoiDuLieuError("Có chi_tieu không thuộc cấu hình")

        # Mỗi năm chỉ thuộc một kỳ. Nhãn sai sẽ làm lệch trung bình hai kỳ.
        nam = df["nam_tai_chinh"]
        if (nam % 1 != 0).any():
            raise LoiDuLieuError("Năm tài chính phải là số nguyên")
        if not nam.between(self._nam_dau, self._nam_cuoi).all():
            raise LoiDuLieuError("Năm tài chính ngoài phạm vi phân tích")
        ky_truoc = nam.between(self._nam_dau, self._moc_truoc)
        ky_sau = nam.between(self._moc_sau, self._nam_cuoi)
        nhan = df["giai_doan"].fillna("")
        dung_truoc = ky_truoc & (nhan == self._truoc)
        dung_sau = ky_sau & (nhan == self._sau)
        if not (dung_truoc | dung_sau).all():
            raise LoiDuLieuError("Năm tài chính không khớp giai_doan")

        # Kiểm tra trước để kết quả không phụ thuộc thứ tự dòng.
        theo_cong_ty = df.groupby("cik")
        for cot in ["symbol", "nhom_nganh", "tong_ho_so_genai_23_26"]:
            if (theo_cong_ty[cot].nunique() > 1).any():
                raise LoiDuLieuError(f"Cùng CIK có nhiều giá trị {cot}")
        theo_nam = df.groupby(["cik", "nam_tai_chinh"])
        if (theo_nam["so_ho_so_genai_nam"].nunique() > 1).any():
            raise LoiDuLieuError("Cùng CIK và năm có nhiều số hồ sơ")

        for cot in ["so_ho_so_genai_nam", "tong_ho_so_genai_23_26"]:
            so_ho_so = df[cot].dropna()
            if (so_ho_so < 0).any() or (so_ho_so % 1 != 0).any():
                raise LoiDuLieuError(f"{cot} phải là số nguyên không âm")

    def _chuyen_bang_rong(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuyển bảng dài thành một dòng cho mỗi doanh nghiệp và năm."""
        self._kiem_tra_cot(df)
        # Làm trên bản sao để giữ nguyên bảng đầu vào cho bước vẽ.
        df = df.copy()
        for cot in ["nam_tai_chinh", "val", "so_ho_so_genai_nam", "tong_ho_so_genai_23_26"]:
            try:
                df[cot] = pd.to_numeric(df[cot], errors="raise")
            except (TypeError, ValueError) as loi:
                raise LoiDuLieuError(f"Cột {cot} cần chứa số") from loi
            if not np.isfinite(df[cot].dropna()).all():
                raise LoiDuLieuError(f"Cột {cot} có giá trị vô hạn")
        self._kiem_tra(df)
        khoa = ["cik", "nam_tai_chinh"]
        # Tổng cả kỳ có thể được ghi ở một năm khác của cùng công ty.
        cot_tong = "tong_ho_so_genai_23_26"
        tong_theo_cik = df.groupby("cik")[cot_tong].first()
        df[cot_tong] = df["cik"].map(tong_theo_cik)

        # Các chỉ tiêu cùng năm dùng chung thông tin. first lấy giá trị đầu có dữ liệu.
        thong_tin = df.drop(columns=["chi_tieu", "val"])
        thong_tin = thong_tin.groupby(khoa).first().sort_index()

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
        # shift(1) đưa số liệu dòng trước xuống cùng dòng với năm đang xét.
        nhom = nam.groupby("cik")
        doanh_thu_truoc = nhom["revenue"].shift(1)
        doanh_thu_truoc = doanh_thu_truoc.replace(0, np.nan)
        nam_truoc = nhom["nam_tai_chinh"].shift(1)
        khoang_cach = nam["nam_tai_chinh"] - nam_truoc
        ty_so = nam["revenue"] / doanh_thu_truoc
        tang_truong = (ty_so - 1) * 100

        # Chỉ so với năm liền trước để tránh tính nhầm mức tăng của nhiều năm.
        hai_nam_lien_tiep = khoang_cach == 1
        nam["tang_truong_dt_pct"] = np.nan
        nam.loc[hai_nam_lien_tiep, "tang_truong_dt_pct"] = tang_truong[hai_nam_lien_tiep]
        return nam

    def trung_binh_hai_ky(self, nam: pd.DataFrame) -> pd.DataFrame:
        """Mỗi công ty có một dòng mỗi kỳ để các công ty có trọng số bằng nhau."""
        # Bước 1. Gộp các năm của cùng công ty trong từng kỳ.
        khoa = ["cik", "nhom_nganh", "giai_doan"]
        nhom_cong_ty = nam.groupby(khoa)
        trung_binh = nhom_cong_ty[self._chi_so].mean().reset_index()

        # Bước 2. Thiếu một kỳ thì bỏ riêng chỉ số đó ở cả hai kỳ.
        # Ví dụ AMZN vẫn được tính CapEx dù thiếu R&D.
        for chi_so in self._chi_so:
            so_ky_co_du_lieu = trung_binh.groupby("cik")[chi_so].count()
            ma_thieu_ky = so_ky_co_du_lieu[so_ky_co_du_lieu < 2].index
            thieu_du_lieu = trung_binh["cik"].isin(ma_thieu_ky)
            trung_binh.loc[thieu_du_lieu, chi_so] = np.nan
        return trung_binh

    def tinh_thay_doi_doanh_nghiep(self, df_nam: pd.DataFrame) -> pd.DataFrame:
        """Tính chênh lệch trung bình kỳ sau trừ kỳ trước theo doanh nghiệp.

        Tham số:
            df_nam: Bảng chỉ số năm do tinh_chi_so_nam trả về.

        Trả về:
            Một dòng mỗi CIK với tổng hồ sơ và các chênh lệch theo điểm phần trăm.
            Chỉ số thiếu cả một giai đoạn có chênh lệch NaN.
        """
        bang = self.trung_binh_hai_ky(df_nam)
        ky_truoc = bang[bang["giai_doan"] == self._truoc]
        ky_sau = bang[bang["giai_doan"] == self._sau]
        trung_binh_truoc = ky_truoc.set_index("cik")
        trung_binh_sau = ky_sau.set_index("cik")

        # Tổng hồ sơ lặp lại ở mỗi năm nên chỉ lấy một lần cho mỗi CIK.
        cot = ["cik", "symbol", "nhom_nganh", "tong_ho_so_genai_23_26"]
        dn = df_nam[cot].drop_duplicates("cik")
        dn = dn.set_index("cik")
        for chi_so in self._chi_so:
            # Pandas ghép theo CIK. Thiếu một kỳ thì chênh lệch cũng thiếu.
            muc_truoc = trung_binh_truoc[chi_so]
            muc_sau = trung_binh_sau[chi_so]
            dn["delta_" + chi_so] = muc_sau - muc_truoc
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
        return self.thong_ke_chi_so(nam, theo)

    def thong_ke_chi_so(self, nam: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tổng hợp bảng chỉ số năm cho cả CSV và biểu đồ."""
        if set(theo) == {"nhom_nganh", "giai_doan"}:
            nam = self.trung_binh_hai_ky(nam)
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
            tong = None
            if len(ho_so) == len(nhom):
                tong = int(ho_so.sum())
            theo_nganh[nganh] = {
                "so_dn_co_du_lieu": len(ho_so),
                "tong_ho_so": tong,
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
        theo_nganh = dn.groupby("nhom_nganh")
        capex_nganh = theo_nganh["delta_capex_pct"].mean()
        capex_nganh = capex_nganh.dropna()

        theo_ma = dn.set_index("symbol")
        capex_dn = theo_ma["delta_capex_pct"].dropna()
        # Tổng chỉ xác định khi biết số hồ sơ của mọi công ty trong mẫu.
        tong_ho_so = None
        if ho_so.notna().all():
            tong_ho_so = int(ho_so.sum())

        ket_qua = {
            "nganh_tang_capex_manh_nhat": None,
            "dn_tang_capex_manh_nhat": None,
            "tong_ho_so_genai_2023_2026": tong_ho_so,
            "dn_nhac_genai_nhieu_nhat": None,
        }
        if not capex_nganh.empty and capex_nganh.max() > 0:
            ket_qua["nganh_tang_capex_manh_nhat"] = capex_nganh.idxmax()
        if not capex_dn.empty and capex_dn.max() > 0:
            ket_qua["dn_tang_capex_manh_nhat"] = capex_dn.idxmax()
        if ho_so.notna().any() and ho_so.max() > 0:
            vi_tri = ho_so.idxmax()
            ket_qua["dn_nhac_genai_nhieu_nhat"] = dn.loc[vi_tri, "symbol"]

        # Xét cả tăng và giảm. Giữ dấu ban đầu để biết chiều thay đổi.
        thay_doi_manh_nhat = {}
        for ten in ("capex", "rd", "bien_ln"):
            thay_doi = dn[f"delta_{ten}_pct"].dropna()
            thay_doi_manh_nhat[ten] = None
            if not thay_doi.empty:
                # Tìm theo độ lớn rồi lấy lại giá trị có dấu để biết tăng hay giảm.
                do_lon = thay_doi.abs()
                vi_tri = do_lon.idxmax()
                thay_doi_manh_nhat[ten] = {
                    "symbol": dn.loc[vi_tri, "symbol"],
                    "thay_doi_dpt": float(thay_doi.loc[vi_tri]),
                }

            trung_binh = thay_doi.mean()
            if pd.isna(trung_binh):
                ket_qua[f"delta_{ten}_tb_dpt"] = None
            else:
                ket_qua[f"delta_{ten}_tb_dpt"] = float(trung_binh)

        ket_qua["thay_doi_theo_nganh"] = self._thay_doi_theo_nganh(dn)
        ket_qua["dn_thay_doi_manh_nhat"] = thay_doi_manh_nhat
        ket_qua["ho_so_genai_theo_nganh"] = self._thong_ke_ho_so_nganh(dn)

        for ten in ("capex", "rd"):
            cot_thay_doi = f"delta_{ten}_pct"
            so_dn, pearson, spearman = self._tinh_tuong_quan(dn, cot_thay_doi)
            ket_qua[f"so_dn_tuong_quan_{ten}"] = so_dn
            ket_qua[f"tuong_quan_pearson_{ten}"] = pearson
            ket_qua[f"tuong_quan_spearman_{ten}"] = spearman
        return ket_qua

    def _thay_doi_theo_nganh(self, dn: pd.DataFrame) -> dict:
        """Tính mức thay đổi trung bình và cỡ mẫu riêng cho từng chỉ số."""
        # Mỗi công ty góp một lần, dù số năm có báo cáo khác nhau.
        theo_nganh = {}
        for nganh, nhom in dn.groupby("nhom_nganh"):
            thong_ke = {}
            for ten in ["capex", "rd", "bien_ln"]:
                thay_doi = nhom["delta_" + ten + "_pct"].dropna()
                thong_ke["so_dn_" + ten] = len(thay_doi)
                thong_ke["delta_" + ten + "_tb_dpt"] = None
                if len(thay_doi) > 0:
                    thong_ke["delta_" + ten + "_tb_dpt"] = float(thay_doi.mean())
            theo_nganh[nganh] = thong_ke
        return theo_nganh

    def _tinh_tuong_quan(
        self, dn: pd.DataFrame, cot_thay_doi: str
    ) -> tuple[int, float | None, float | None]:
        """Tính cỡ mẫu, Pearson và Spearman cho một chỉ số đầu tư."""
        # Chỉ so sánh các doanh nghiệp có cả số hồ sơ và mức thay đổi.
        hai_cot = ["tong_ho_so_genai_23_26", cot_thay_doi]
        du_lieu_cap = dn[hai_cot].dropna()
        ho_so = du_lieu_cap["tong_ho_so_genai_23_26"]
        thay_doi = du_lieu_cap[cot_thay_doi]

        # Nếu một cột chỉ có một giá trị thì tương quan không xác định.
        if ho_so.nunique() < 2 or thay_doi.nunique() < 2:
            return len(du_lieu_cap), None, None

        pearson = ho_so.corr(thay_doi)
        # Spearman là tương quan Pearson giữa hai dãy thứ hạng.
        # Các công ty bằng điểm cùng nhận hạng trung bình.
        hang_ho_so = ho_so.rank(method="average")
        hang_thay_doi = thay_doi.rank(method="average")
        spearman = hang_ho_so.corr(hang_thay_doi)
        return len(du_lieu_cap), float(pearson), float(spearman)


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
