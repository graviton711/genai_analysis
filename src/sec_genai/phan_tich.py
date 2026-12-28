"""Phân tích tỷ trọng đầu tư, hiệu quả tài chính và số hồ sơ đề cập GenAI."""

from pathlib import Path

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieuError, ThieuCotError

DUONG_DAN_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"


class BoPhanTich:
    """Tính chỉ số tài chính theo năm và so sánh hai giai đoạn theo doanh nghiệp.

    Tham số:
        cau_hinh: Cấu hình dự án dùng cho mọi phương thức; khi không được
            truyền, bộ phân tích tự đọc cau_hinh.yaml ở gốc kho.

    Trả về:
        Thể hiện BoPhanTich giữ các năm, giai đoạn và cột cấu hình để tính
        các bảng chỉ số năm, thay đổi theo doanh nghiệp và độ bền vững.

    Ngoại lệ:
        LoiCauHinhError: Khi cấu hình mặc định thiếu khóa bắt buộc.
    """

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Đọc lược đồ bảng sạch và hai giai đoạn phân tích.

        Tham số:
            cau_hinh: Cấu hình dự án, mặc định đọc cau_hinh.yaml ở gốc kho
                theo vị trí tệp này, không phụ thuộc thư mục làm việc.

        Trả về:
            Không có giá trị trả về.

        Ngoại lệ:
            LoiCauHinhError: Khi cấu hình thiếu khóa bắt buộc.
        """
        if cau_hinh is None:
            cau_hinh = CauHinh.tu_yaml(DUONG_DAN_CAU_HINH)
        self._cau_hinh = cau_hinh
        self._nam_dau = cau_hinh["nam_bat_dau"]
        self._nam_cuoi = cau_hinh["nam_ket_thuc"]
        self._moc_truoc, self._moc_sau = cau_hinh["moc_chia_giai_doan"]
        self._truoc, self._sau = cau_hinh["giai_doan"]
        self._chi_tieu = cau_hinh["chi_tieu_chuan"]
        self._cot_sach = cau_hinh["cot_sach"]
        self._nguong_so_dn_tuong_quan = int(
            cau_hinh["nguong_so_dn_tuong_quan_nganh"]
        )
        self._so_dn_hang_dau = int(cau_hinh["so_dn_hang_dau_do_ben_vung"])
        self._so_nam_toi_thieu = int(cau_hinh["so_nam_toi_thieu_trung_binh"])
        # Ten cot chi so suy tu chi_tieu_chuan; thu tu va ten cot giu nguyen.
        anh_xa_chi_so = (
            ("capex", "capex_pct"),
            ("rd", "rd_pct"),
            ("net_income", "bien_ln_pct"),
            ("revenue", "tang_truong_dt_pct"),
        )
        self._chi_so = [
            cot for ten, cot in anh_xa_chi_so if ten in self._chi_tieu
        ]

    @property
    def moc_chia_giai_doan(self) -> tuple[int, int]:
        """Cung cấp hai năm ở ranh giới giữa các giai đoạn.

        Tham số:
            Không nhận tham số; thuộc tính chỉ đọc cấu hình đã lưu.

        Trả về:
            Năm cuối kỳ trước và năm đầu kỳ sau.

        Ngoại lệ:
            Không phát sinh; hai mốc được đọc từ cấu hình khi khởi tạo.
        """
        return self._moc_truoc, self._moc_sau

    def __repr__(self) -> str:
        """Mô tả hai giai đoạn đang so sánh.

        Trả về:
            Chuỗi biểu diễn bộ phân tích để ghi nhật ký.
        """
        return f"BoPhanTich(moc={self._truoc} vs {self._sau})"

    def _kiem_tra_cot(self, df: pd.DataFrame) -> None:
        """Kiểm tra bảng rỗng và tên cột trước khi đọc giá trị.

        Tham số:
            df: Bảng sạch dạng dài cần kiểm tra cột.

        Trả về:
            Không có giá trị trả về.

        Ngoại lệ:
            LoiDuLieuError: Khi bảng rỗng.
            ThieuCotError: Khi thiếu cột trong lược đồ bảng sạch.
        """
        thieu = set(self._cot_sach) - set(df.columns)
        if df.empty:
            raise LoiDuLieuError("Bảng dữ liệu sạch rỗng")
        if thieu:
            raise ThieuCotError(f"Thiếu cột: {', '.join(sorted(thieu))}")

    def _kiem_tra(self, df: pd.DataFrame) -> None:
        """Kiểm tra khóa và các giá trị dùng để tính thống kê.

        Tham số:
            df: Bảng sạch đã ép kiểu số, cần kiểm tra khóa và nhãn kỳ.

        Trả về:
            Không có giá trị trả về.

        Ngoại lệ:
            LoiDuLieuError: Khi khóa thiếu hoặc trùng, năm ngoài phạm vi,
                nhãn giai đoạn sai, hoặc thông tin doanh nghiệp mâu thuẫn.
        """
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
        """Chuyển bảng dài thành một dòng cho mỗi doanh nghiệp và năm.

        Tham số:
            df: Bảng sạch dạng dài với mỗi chỉ tiêu có một dòng riêng.

        Trả về:
            Bảng rộng một dòng cho mỗi CIK và năm tài chính.

        Ngoại lệ:
            ThieuCotError: Khi thiếu cột của bảng sạch.
            LoiDuLieuError: Khi bảng không hợp lệ hoặc cột số chứa chữ
                hay giá trị vô hạn.
        """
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
        """Mỗi công ty có một dòng mỗi kỳ để các công ty có trọng số bằng nhau.

        Tham số:
            nam: Bảng chỉ số năm do `tinh_chi_so_nam` trả về.

        Trả về:
            Bảng trung bình mỗi doanh nghiệp và giai đoạn; chỉ số thiếu
            một kỳ bị đặt NaN ở cả hai kỳ của doanh nghiệp đó. Kỳ có ít
            năm dữ liệu hơn ``so_nam_toi_thieu_trung_binh`` trong cấu
            hình cũng bị đặt NaN cho chỉ số tương ứng.

        Ngoại lệ:
            KeyError: Khi bảng đầu vào thiếu cột nhóm, kỳ hoặc chỉ số.
        """
        # Bước 1. Gộp các năm của cùng công ty trong từng kỳ.
        khoa = ["cik", "nhom_nganh", "giai_doan"]
        nhom_cong_ty = nam.groupby(khoa)
        trung_binh = nhom_cong_ty[self._chi_so].mean().reset_index()

        # Bước 1b. Kỳ có ít năm dữ liệu hơn ngưỡng cấu hình thì bỏ chỉ số
        # đó ở kỳ này; ngưỡng là so_nam_toi_thieu_trung_binh trong YAML.
        for chi_so in self._chi_so:
            so_nam = nhom_cong_ty[chi_so].count()
            it = so_nam[so_nam < self._so_nam_toi_thieu].index
            mask = trung_binh.set_index(khoa).index.isin(it)
            trung_binh.loc[mask, chi_so] = np.nan

        # Bước 2. Thiếu một kỳ thì bỏ riêng chỉ số đó ở cả hai kỳ.
        # Một doanh nghiệp vẫn được tính CapEx dù thiếu R&D.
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

        Ngoại lệ:
            KeyError: Khi bảng đầu vào thiếu cột định danh, hồ sơ hoặc
                chỉ số do không phải đầu ra của `tinh_chi_so_nam`.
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
        """Tổng hợp bảng chỉ số năm cho cả CSV và biểu đồ.

        Tham số:
            nam: Bảng chỉ số năm do `tinh_chi_so_nam` trả về.
            theo: Các cột dùng để nhóm bảng; nhóm ngành và giai đoạn làm
                mỗi doanh nghiệp góp đúng một lần vào mỗi kỳ.

        Trả về:
            Một dòng mỗi nhóm với trung bình, trung vị và độ lệch chuẩn
            mẫu của các chỉ số theo năm hoặc theo trung bình hai kỳ.

        Ngoại lệ:
            KeyError: Khi bảng đầu vào thiếu cột được chọn để nhóm.
        """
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

    @staticmethod
    def _trung_binh(series: pd.Series) -> float | None:
        """Tính trung bình các giá trị không thiếu của một chuỗi số.

        Tham số:
            series: Các giá trị có thể chứa giá trị thiếu.

        Trả về:
            Trung bình dạng float, hoặc None nếu không còn giá trị nào.
        """
        gia_tri = series.dropna()
        if len(gia_tri) == 0:
            return None
        return float(gia_tri.mean())

    @staticmethod
    def _trung_vi_delta(series: pd.Series) -> float | None:
        """Tính trung vị của các chênh lệch có tối thiểu hai giá trị không thiếu.

        Tham số:
            series: Các chênh lệch theo điểm phần trăm, có thể chứa NaN.

        Trả về:
            Trung vị dạng float, hoặc None nếu có ít hơn hai giá trị không thiếu.
        """
        gia_tri = series.dropna()
        if len(gia_tri) < 2:
            return None
        return float(gia_tri.median())

    def _thong_ke_ho_so_nganh(self, dn: pd.DataFrame) -> dict[str, object]:
        """So sánh số hồ sơ bình quân và trung vị mỗi doanh nghiệp giữa các nhóm.

        Tham số:
            dn: Bảng mỗi doanh nghiệp một dòng với nhóm ngành và tổng hồ sơ.

        Trả về:
            Từ điển thống kê hồ sơ theo nhóm ngành cùng nhóm cao nhất,
            thấp nhất và tỷ số trung bình tương ứng khi xác định được.
        """
        theo_nganh = {}
        binh_quan = {}
        for nganh, nhom in dn.groupby("nhom_nganh"):
            ho_so = nhom["tong_ho_so_genai_23_26"].dropna()
            trung_binh = None
            trung_vi = None
            if len(ho_so) > 0:
                trung_binh = float(ho_so.mean())
                # Trung vị của một doanh nghiệp là chính số hồ sơ của doanh nghiệp đó.
                trung_vi = float(ho_so.median())
                binh_quan[nganh] = trung_binh
            tong = None
            if len(ho_so) == len(nhom):
                tong = int(ho_so.sum())
            theo_nganh[nganh] = {
                "so_dn_co_du_lieu": len(ho_so),
                "tong_ho_so": tong,
                "ho_so_trung_binh_moi_dn": trung_binh,
                "ho_so_trung_vi_moi_dn": trung_vi,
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
            Khối ``do_ben_vung`` gồm trung vị toàn mẫu, các phép loại trừ
            ngoại lai xác định từ dữ liệu, loại năm cuối và tương quan
            trong ngành; xem `_tinh_do_ben_vung` để biết từng phép tính.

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
        ket_qua["do_ben_vung"] = self._tinh_do_ben_vung(dn, nam)

        for ten in ("capex", "rd"):
            cot_thay_doi = f"delta_{ten}_pct"
            so_dn, pearson, spearman = self._tinh_tuong_quan(dn, cot_thay_doi)
            ket_qua[f"so_dn_tuong_quan_{ten}"] = so_dn
            ket_qua[f"tuong_quan_pearson_{ten}"] = pearson
            ket_qua[f"tuong_quan_spearman_{ten}"] = spearman
        return ket_qua

    def _thay_doi_theo_nganh(self, dn: pd.DataFrame) -> dict:
        """Tính mức thay đổi trung bình, trung vị và cỡ mẫu riêng cho từng chỉ số.

        Tham số:
            dn: Bảng mỗi doanh nghiệp một dòng với các cột ``delta_*_pct``.

        Trả về:
            Từ điển theo nhóm ngành; mỗi chỉ số có số doanh nghiệp, trung
            bình và trung vị (None khi có ít hơn hai giá trị không thiếu),
            kèm số doanh nghiệp có chênh lệch CapEx dương/âm.

        Ngoài trung bình, mỗi nhóm có thêm trung vị của các chênh lệch
        (None khi chỉ tiêu đó có ít hơn hai doanh nghiệp không thiếu) và số
        doanh nghiệp có chênh lệch CapEx dương/âm (NaN không tính vào cả hai).
        """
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
                thong_ke["delta_" + ten + "_trung_vi_dpt"] = self._trung_vi_delta(
                    nhom["delta_" + ten + "_pct"]
                )
            capex = nhom["delta_capex_pct"].dropna()
            thong_ke["so_dn_capex_tang"] = int((capex > 0).sum())
            thong_ke["so_dn_capex_giam"] = int((capex < 0).sum())
            theo_nganh[nganh] = thong_ke
        return theo_nganh

    def _xac_dinh_ma_loai_tru_do_ben_vung(
        self, dn: pd.DataFrame
    ) -> dict[str, object]:
        """Xác định nhóm hàng đầu và các mã loại trừ cho độ bền vững CapEx.

        Tham số:
            dn: Bảng mỗi doanh nghiệp một dòng với các cột
                ``delta_capex_pct``, ``symbol`` và ``nhom_nganh``.

        Trả về:
            Từ điển gồm ``nhom_hang_dau`` (nhóm có trung bình chênh lệch
            CapEx cao nhất, hoặc None), ``hai_ma_hang_dau`` (tối đa
            ``so_dn_hang_dau_do_ben_vung`` mã có chênh lệch lớn nhất trong
            nhóm đó), ``ma_hang_dau`` (mã lớn
            nhất của nhóm đó) và ``ma_hang_dau_nhom_ke_tiep`` (mã lớn nhất
            của nhóm có trung bình cao thứ hai, hoặc None). Thiếu dữ liệu
            hợp lệ cho các giá trị None hoặc danh sách rỗng.

        Ngoại lệ:
            Không phát sinh; bảng rỗng hoặc thiếu cột trả về giá trị
            khuyết tương ứng để các phép tính gọi hàm này hạ xuống None.
        """
        ket_qua: dict[str, object] = {
            "nhom_hang_dau": None,
            "hai_ma_hang_dau": [],
            "ma_hang_dau": None,
            "ma_hang_dau_nhom_ke_tiep": None,
        }
        cot_can = ["delta_capex_pct", "symbol", "nhom_nganh"]
        if dn.empty or any(cot not in dn.columns for cot in cot_can):
            return ket_qua
        hop_le = dn.dropna(subset=cot_can)
        if hop_le.empty:
            return ket_qua
        trung_binh_nhom = (
            hop_le.groupby("nhom_nganh")["delta_capex_pct"]
            .mean()
            .dropna()
            .sort_values(ascending=False, kind="mergesort")
        )
        if trung_binh_nhom.empty:
            return ket_qua
        cac_nhom_xep_hang = list(trung_binh_nhom.index)
        ket_qua["nhom_hang_dau"] = cac_nhom_xep_hang[0]

        def _cac_ma_lon_nhat(nhom: object, so_luong: int) -> list[str]:
            """Lấy tối đa ``so_luong`` mã lớn nhất của một nhóm ngành.

            Tham số:
                nhom: Tên nhóm ngành cần xếp hạng theo chênh lệch CapEx.
                so_luong: Số mã tối đa cần lấy.

            Trả về:
                Danh sách mã đã khử trùng theo thứ tự chênh lệch giảm dần.
            """
            cac_ma: list[str] = []
            dong = hop_le[hop_le["nhom_nganh"] == nhom].sort_values(
                "delta_capex_pct", ascending=False, kind="mergesort"
            )
            for ma in dong["symbol"]:
                ma_chuoi = str(ma)
                if ma_chuoi not in cac_ma:
                    cac_ma.append(ma_chuoi)
                if len(cac_ma) >= so_luong:
                    break
            return cac_ma

        hai_ma = _cac_ma_lon_nhat(
            cac_nhom_xep_hang[0], self._so_dn_hang_dau
        )
        ket_qua["hai_ma_hang_dau"] = hai_ma
        ket_qua["ma_hang_dau"] = hai_ma[0] if hai_ma else None
        if len(cac_nhom_xep_hang) >= 2:
            ma_ke_tiep = _cac_ma_lon_nhat(cac_nhom_xep_hang[1], 1)
            ket_qua["ma_hang_dau_nhom_ke_tiep"] = (
                ma_ke_tiep[0] if ma_ke_tiep else None
            )
        return ket_qua

    def _tinh_do_ben_vung(self, dn: pd.DataFrame, nam: pd.DataFrame) -> dict:
        """Tính các thống kê độ bền vững của chênh lệch CapEx và tương quan GenAI.

        Tham số:
            dn: Bảng mỗi doanh nghiệp một dòng với các cột ``delta_*_pct``
                và ``tong_ho_so_genai_23_26`` do `tinh_thay_doi_doanh_nghiep` tạo.
            nam: Bảng chỉ số năm do `tinh_chi_so_nam` tạo, dùng cho phép
                loại năm cuối.

        Trả về:
            Từ điển gồm các khối:

            - ``toan_mau``: trung vị toàn mẫu của ba chênh lệch, số doanh
              nghiệp CapEx tăng/giảm, tỷ trọng của hai doanh nghiệp có
              chênh lệch CapEx lớn nhất trong nhóm có trung bình chênh
              lệch CapEx cao nhất trong tổng có dấu của mọi doanh nghiệp
              có dữ liệu, và trung bình chênh lệch CapEx sau khi loại
              hai doanh nghiệp đó.
            - ``bo_nam_cuoi``: loại năm cuối (``nam_ket_thuc`` trong cấu
              hình, lấy từ cấu hình chứ không viết cố định) khỏi bảng năm
              ở cả hai kỳ, tính lại trung bình mỗi doanh nghiệp mỗi kỳ
              bằng `trung_binh_hai_ky` qua `tinh_thay_doi_doanh_nghiep`,
              rồi bình quân chênh lệch (kỳ sau trừ kỳ trước) trên các
              doanh nghiệp. Năm cuối chỉ thuộc kỳ sau nên kỳ trước không
              đổi; doanh nghiệp chỉ có năm cuối ở kỳ sau sẽ có chênh lệch
              NaN và bị loại riêng theo từng chỉ số như logic hai kỳ.
            - ``bo_dn_hang_dau``: Pearson và Spearman giữa tổng hồ sơ
              GenAI và chênh lệch CapEx sau khi loại doanh nghiệp có
              chênh lệch CapEx lớn nhất trong nhóm hàng đầu; khối này còn
              có trung bình chênh lệch CapEx của nhóm hàng đầu sau khi
              loại doanh nghiệp đó.
            - ``bo_dn_hang_dau_va_nganh_ke_tiep``: Pearson và Spearman
              sau khi loại doanh nghiệp lớn nhất của nhóm hàng đầu cùng
              doanh nghiệp lớn nhất của nhóm có trung bình chênh lệch
              CapEx cao thứ hai.
            - ``trong_nganh_pearson_capex``: Pearson trong từng nhóm ngành,
              None khi có ít hơn ``nguong_so_dn_tuong_quan_nganh`` cặp đủ
              dữ liệu hoặc một trục không có phương sai.
            - Số doanh nghiệp không có hồ sơ và trung vị chênh lệch CapEx
              của nhóm có/không có hồ sơ.

        Các hệ số tương quan dùng `_tinh_tuong_quan` như các hệ số chính.
        Trung vị chênh lệch dùng `_trung_vi_delta` (None khi ít hơn hai
        giá trị); trung bình dùng `_trung_binh` (None khi không còn giá trị).
        Thiếu nhóm hoặc mã hợp lệ làm các phép tính loại trừ tương ứng
        nhận None thay vì vỡ với dữ liệu tổng hợp nhỏ; mọi mã và nhóm
        được chọn từ dữ liệu qua `_xac_dinh_ma_loai_tru_do_ben_vung`.
        """
        capex = dn["delta_capex_pct"]
        capex_khong_thieu = capex.dropna()
        tang = int((capex_khong_thieu > 0).sum())
        giam = int((capex_khong_thieu < 0).sum())

        xac_dinh = self._xac_dinh_ma_loai_tru_do_ben_vung(dn)
        nhom_hang_dau = xac_dinh["nhom_hang_dau"]
        hai_ma_hang_dau = list(xac_dinh["hai_ma_hang_dau"])  # type: ignore[arg-type]
        ma_hang_dau = xac_dinh["ma_hang_dau"]
        ma_hang_dau_ke_tiep = xac_dinh["ma_hang_dau_nhom_ke_tiep"]

        ty_trong = None
        tong_tat_ca = float(capex_khong_thieu.sum())
        if len(hai_ma_hang_dau) == self._so_dn_hang_dau and tong_tat_ca != 0:
            theo_ma = (
                dn.dropna(subset=["delta_capex_pct", "symbol"])
                .drop_duplicates("symbol")
                .set_index("symbol")["delta_capex_pct"]
            )
            if set(hai_ma_hang_dau) <= set(theo_ma.index):
                ty_trong = float(theo_ma.loc[hai_ma_hang_dau].sum() / tong_tat_ca)

        bo_ca_hai_ma = dn[~dn["symbol"].isin(hai_ma_hang_dau)]

        # bo_nam_cuoi: loại năm cuối khỏi cả hai kỳ rồi tính lại chênh lệch.
        nam_khong_cuoi = nam[nam["nam_tai_chinh"] != self._nam_cuoi]
        if nam_khong_cuoi.empty:
            bn_capex = bn_rd = bn_bien = None
        else:
            dn_khong_cuoi = self.tinh_thay_doi_doanh_nghiep(nam_khong_cuoi)
            bn_capex = self._trung_binh(dn_khong_cuoi["delta_capex_pct"])
            bn_rd = self._trung_binh(dn_khong_cuoi["delta_rd_pct"])
            bn_bien = self._trung_binh(dn_khong_cuoi["delta_bien_ln_pct"])

        if ma_hang_dau is None:
            khong_hang_dau = dn
        else:
            khong_hang_dau = dn[dn["symbol"] != ma_hang_dau]
        _, pearson_bo, spearman_bo = self._tinh_tuong_quan(
            khong_hang_dau, "delta_capex_pct"
        )
        delta_nhom_hang_dau = None
        if nhom_hang_dau is not None and ma_hang_dau is not None:
            delta_nhom_hang_dau = self._trung_binh(
                khong_hang_dau[
                    khong_hang_dau["nhom_nganh"] == nhom_hang_dau
                ]["delta_capex_pct"]
            )

        # Phép nhạy thứ hai loại mã đầu của nhóm hàng đầu và mã đầu của
        # nhóm cao thứ hai; giữ đúng định nghĩa cũ của phép tính này.
        cac_ma_loai_ke_tiep: list[str] = []
        if ma_hang_dau is not None:
            cac_ma_loai_ke_tiep.append(str(ma_hang_dau))
        if (
            ma_hang_dau_ke_tiep is not None
            and str(ma_hang_dau_ke_tiep) not in cac_ma_loai_ke_tiep
        ):
            cac_ma_loai_ke_tiep.append(str(ma_hang_dau_ke_tiep))
        khong_hang_dau_va_ke_tiep = dn[~dn["symbol"].isin(cac_ma_loai_ke_tiep)]
        _, pearson_bo_hai, spearman_bo_hai = self._tinh_tuong_quan(
            khong_hang_dau_va_ke_tiep, "delta_capex_pct"
        )

        trong_nganh: dict[object, float | None] = {}
        for nganh, nhom in dn.groupby("nhom_nganh"):
            so_cap_du_lieu, pearson, _ = self._tinh_tuong_quan(nhom, "delta_capex_pct")
            gia_tri = (
                pearson
                if so_cap_du_lieu >= self._nguong_so_dn_tuong_quan
                else None
            )
            if gia_tri is not None and pd.isna(gia_tri):
                gia_tri = None
            trong_nganh[nganh] = gia_tri

        tong_ho_so = dn["tong_ho_so_genai_23_26"]
        co_ho_so = dn[tong_ho_so > 0]
        khong_co = dn[tong_ho_so == 0]

        return {
            "toan_mau": {
                "trung_vi_delta_capex_dpt": self._trung_vi_delta(dn["delta_capex_pct"]),
                "trung_vi_delta_rd_dpt": self._trung_vi_delta(dn["delta_rd_pct"]),
                "trung_vi_delta_bien_ln_dpt": self._trung_vi_delta(
                    dn["delta_bien_ln_pct"]
                ),
                "so_dn_capex_tang": tang,
                "so_dn_capex_giam": giam,
                "ty_trong_hai_dn_hang_dau_trong_tong_chenh_capex": ty_trong,
                "delta_capex_tb_bo_hai_dn_hang_dau_dpt": self._trung_binh(
                    bo_ca_hai_ma["delta_capex_pct"]
                ),
            },
            "bo_nam_cuoi": {
                "delta_capex_tb_dpt": bn_capex,
                "delta_rd_tb_dpt": bn_rd,
                "delta_bien_ln_tb_dpt": bn_bien,
            },
            "bo_dn_hang_dau": {
                "pearson_capex": pearson_bo,
                "spearman_capex": spearman_bo,
                "delta_capex_tb_nhom_hang_dau_dpt": delta_nhom_hang_dau,
            },
            "bo_dn_hang_dau_va_nganh_ke_tiep": {
                "pearson_capex": pearson_bo_hai,
                "spearman_capex": spearman_bo_hai,
            },
            "trong_nganh_pearson_capex": trong_nganh,
            "so_dn_khong_co_ho_so": int((tong_ho_so == 0).sum()),
            "trung_vi_delta_capex_co_ho_so_dpt": self._trung_vi_delta(
                co_ho_so["delta_capex_pct"]
            ),
            "trung_vi_delta_capex_khong_co_ho_so_dpt": self._trung_vi_delta(
                khong_co["delta_capex_pct"]
            ),
        }

    def _tinh_tuong_quan(
        self, dn: pd.DataFrame, cot_thay_doi: str
    ) -> tuple[int, float | None, float | None]:
        """Tính cỡ mẫu, Pearson và Spearman cho một chỉ số đầu tư.

        Tham số:
            dn: Bảng mỗi doanh nghiệp một dòng với tổng hồ sơ GenAI và
                cột chênh lệch cần đối chiếu.
            cot_thay_doi: Tên cột chênh lệch theo điểm phần trăm.

        Trả về:
            Bộ gồm số cặp đủ dữ liệu và hai hệ số tương quan; hệ số là
            None khi một trục không có phương sai.
        """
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
        Từ điển gồm mức thay đổi tài chính kèm trung vị theo ngành, tổng hồ sơ,
        thứ hạng, tương quan và khối ``do_ben_vung`` (xem `BoPhanTich.tra_loi`).

    Ngoại lệ:
        ThieuCotError: Khi bảng sạch thiếu cột bắt buộc.
        LoiDuLieuError: Khi bảng rỗng hoặc dữ liệu vi phạm điều kiện tính chỉ số năm.
    """
    return BoPhanTich().tra_loi(df)
