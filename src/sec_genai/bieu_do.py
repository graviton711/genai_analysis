"""Vẽ bốn biểu đồ tài chính và hồ sơ GenAI từ bảng dữ liệu sạch."""

from pathlib import Path
from textwrap import fill

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieuError, ThieuCotError
from .phan_tich import BoPhanTich

DUONG_DAN_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"


class BoVeBieuDo:
    """Xuất biểu đồ PNG theo cấu hình của dự án."""

    def __init__(
        self, cau_hinh: CauHinh | None = None, ho_so: pd.DataFrame | None = None
    ) -> None:
        """Chuẩn bị cấu hình và nguồn hồ sơ cho biểu đồ theo năm.

        Tham số:
            cau_hinh: Cấu hình dự án, mặc định đọc cau_hinh.yaml ở gốc kho
                theo vị trí tệp này, không phụ thuộc thư mục làm việc.
            ho_so: Bảng EFTS theo cik và nam_nop. Khi thiếu bảng này, H3 chỉ
                tính hồ sơ của các năm có dữ liệu tài chính tương ứng.

        Ngoại lệ:
            LoiCauHinhError: Khi cấu hình thiếu khóa bắt buộc.
        """
        if cau_hinh is None:
            cau_hinh = CauHinh.tu_yaml(DUONG_DAN_CAU_HINH)
        self._ho_so = ho_so
        self._phan_tich = BoPhanTich(cau_hinh)
        self._dpi = max(150, cau_hinh["dpi_bieu_do"])
        self._giai_doan = cau_hinh["giai_doan"]
        self._nam_dau = cau_hinh["nam_bat_dau"]
        self._nam_cuoi = cau_hinh["nam_ket_thuc"]

    def __repr__(self) -> str:
        """Mô tả độ phân giải dùng khi xuất ảnh.

        Trả về:
            Chuỗi biểu diễn bộ vẽ kèm số dpi.
        """
        return f"BoVeBieuDo(dpi={self._dpi})"

    def _ve_dau_tu(self, nam: pd.DataFrame) -> Figure:
        """So sánh tỷ trọng CapEx và R&D trung bình theo ngành và giai đoạn."""
        hinh = Figure(figsize=(12, 6), layout="constrained")
        truc = hinh.subplots(1, 2)
        truoc, sau = self._giai_doan
        # Dùng đúng các giá trị trung bình đã tính cho bảng CSV theo ngành.
        bang = self._phan_tich.thong_ke_chi_so(nam, ["nhom_nganh", "giai_doan"])
        ky_truoc = bang[bang["giai_doan"] == truoc].set_index("nhom_nganh")
        ky_sau = bang[bang["giai_doan"] == sau].set_index("nhom_nganh")
        cac_nganh = sorted(nam["nhom_nganh"].unique())
        chi_so = [("capex_pct", "CapEx"), ("rd_pct", "R&D")]
        for vi_tri_truc in range(len(chi_so)):
            cot, ten = chi_so[vi_tri_truc]
            ax = truc[vi_tri_truc]
            cot_trung_binh = cot + "_mean"
            ty_le = pd.DataFrame(index=cac_nganh)
            ty_le[truoc] = ky_truoc[cot_trung_binh]
            ty_le[sau] = ky_sau[cot_trung_binh]

            # Mỗi ngành có hai cột nằm hai bên vị trí nhãn ngành.
            vi_tri = np.arange(len(ty_le))
            ax.bar(vi_tri - 0.2, ty_le[truoc], width=0.38, color="#466692", label=truoc)
            ax.bar(vi_tri + 0.2, ty_le[sau], width=0.38, color="#008476", label=sau)
            ten_nganh = []
            for nganh in ty_le.index:
                ten_nganh.append(fill(nganh, 15))
            ax.set_xticks(vi_tri, ten_nganh, fontsize=9)
            ax.set_title(f"{ten} / Doanh thu")
            ax.set_ylabel("Tỷ trọng trung bình (%)")
            ax.set_xlabel("Nhóm ngành GICS")
            ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.07), ncols=2)
        return hinh

    def _ve_hieu_qua(self, dn: pd.DataFrame) -> Figure:
        """Xếp hạng doanh nghiệp theo thay đổi biên lợi nhuận và tăng trưởng."""
        hinh = Figure(figsize=(12, max(5, len(dn) * 0.31 + 2)), layout="constrained")
        chi_so = [
            ("delta_bien_ln_pct", "Biên lợi nhuận ròng"),
            ("delta_tang_truong_dt_pct", "Tăng trưởng doanh thu"),
        ]
        truc = hinh.subplots(1, 2)
        mau_tang = "#008476"
        mau_giam = "#bd502d"
        for vi_tri_truc in range(len(chi_so)):
            cot, ten = chi_so[vi_tri_truc]
            ax = truc[vi_tri_truc]
            # Chỉ xếp hạng công ty có đủ dữ liệu của chỉ số đang vẽ.
            bang = dn.dropna(subset=[cot])
            bang = bang.sort_values(cot)
            mau = []
            for gia_tri in bang[cot]:
                if gia_tri >= 0:
                    mau.append(mau_tang)
                else:
                    mau.append(mau_giam)
            ax.barh(range(len(bang)), bang[cot], color=mau)
            ax.set_yticks(range(len(bang)), bang["symbol"])
            ax.axvline(0, color="#263747", linewidth=0.8)
            ax.set_title(ten)
            ax.set_xlabel("Mức thay đổi (điểm phần trăm)")
            ax.set_ylabel("Mã doanh nghiệp")
        # Chú giải trong ảnh: góc trên-trái của panel đầu luôn trống vì các
        # thanh âm (cam) nằm ở dưới và thanh dương nhất nằm ở trên hướng phải.
        truc[0].legend(
            handles=[Patch(color=mau_tang, label="Tăng"), Patch(color=mau_giam, label="Giảm")],
            loc="upper left",
            fontsize=9,
        )
        return hinh

    def _kiem_tra_efts(self) -> None:
        """Kiểm tra bảng đếm hồ sơ theo doanh nghiệp và năm nộp."""
        # EFTS đã đếm theo công ty và năm. Hai dòng cùng khóa sẽ nhân đôi hồ sơ.
        for cot in ["cik", "nam_nop", "so_ho_so_genai_nam"]:
            if cot not in self._ho_so.columns:
                raise ThieuCotError(f"Thiếu cột EFTS: {cot}")
            if self._ho_so[cot].isna().any():
                raise LoiDuLieuError(f"EFTS thiếu giá trị {cot}")
        if self._ho_so.duplicated(["cik", "nam_nop"]).any():
            raise LoiDuLieuError("Trùng cik và nam_nop trong EFTS")
        so_ho_so = self._ho_so["so_ho_so_genai_nam"]
        if (so_ho_so < 0).any() or (so_ho_so % 1 != 0).any():
            raise LoiDuLieuError("Số hồ sơ EFTS phải là số nguyên không âm")

    def _ve_ho_so(self, nam: pd.DataFrame, mau_nganh: dict[str, str]) -> Figure:
        """Đếm hồ sơ theo năm nộp, gắn ngành một lần cho mỗi CIK trong mẫu."""
        cac_nam = range(self._nam_dau, self._nam_cuoi + 1)
        if self._ho_so is None:
            # Bảng sạch chỉ chứa các năm có kỳ tài chính tương ứng.
            ho_so = nam.rename(columns={"nam_tai_chinh": "nam_nop"})
            nhan = "Năm nộp hồ sơ có dữ liệu tài chính tương ứng"
        else:
            self._kiem_tra_efts()
            doanh_nghiep = nam[["cik", "nhom_nganh"]].drop_duplicates()
            ho_so = self._ho_so.merge(doanh_nghiep, on="cik", how="inner", validate="many_to_one")
            nhan = f"Năm nộp hồ sơ SEC EFTS ({len(doanh_nghiep)} doanh nghiệp trong mẫu)"
        # Tạo đủ các năm trên trục ngang, rồi tính tổng từng ngành theo năm nộp.
        bang = pd.DataFrame(index=cac_nam)
        for nganh in mau_nganh:
            nhom = ho_so[ho_so["nhom_nganh"] == nganh]
            # Nếu cả năm thiếu số liệu, giữ ô trống để phân biệt với 0 hồ sơ.
            theo_nam = nhom.groupby("nam_nop")
            tong_nam = theo_nam["so_ho_so_genai_nam"].sum(min_count=1)
            bang[nganh] = tong_nam
        if self._ho_so is not None:
            # EFTS đủ cả mẫu. Những năm thiếu báo cáo tài chính vẫn có thể có hồ sơ.
            bang = bang.fillna(0)
        hinh = Figure(figsize=(11, 6), layout="constrained")
        ax = hinh.subplots()
        for nganh, mau in mau_nganh.items():
            ax.plot(bang.index, bang[nganh], marker="o", color=mau, label=nganh)
        ax.set_xticks(cac_nam)
        ax.set_xlabel(nhan)
        ax.set_ylabel("Số hồ sơ đề cập GenAI")
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_ylim(bottom=0)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, fontsize=9)
        return hinh

    def _ve_tuong_quan(self, dn: pd.DataFrame, mau_nganh: dict[str, str]) -> Figure:
        """Đối chiếu tổng hồ sơ GenAI với thay đổi tỷ trọng CapEx từng doanh nghiệp."""
        hinh = Figure(figsize=(11, 6), layout="constrained")
        ax = hinh.subplots()
        for nganh, mau in mau_nganh.items():
            # Mỗi điểm cần đủ hai giá trị như khi tính tương quan.
            nhom = dn[dn["nhom_nganh"] == nganh]
            nhom = nhom.dropna(subset=["tong_ho_so_genai_23_26", "delta_capex_pct"])
            if nhom.empty:
                continue
            ax.scatter(
                nhom["tong_ho_so_genai_23_26"], nhom["delta_capex_pct"],
                color=mau, label=nganh, s=65, alpha=0.8,
            )
        if not ax.collections:
            ax.text(0.5, 0.5, "Thiếu cặp dữ liệu để tính tương quan", transform=ax.transAxes, ha="center")
        ax.axhline(0, color="#263747", linewidth=0.8)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlabel(f"Số hồ sơ đề cập GenAI ({self._giai_doan[1]})")
        ax.set_ylabel("Thay đổi tỷ trọng CapEx / Doanh thu (điểm phần trăm)")
        if ax.collections:
            ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, fontsize=9)
        return hinh

    def _luu_hinh(
        self, thu_muc_ra: Path, hinh: Figure, ten: str, tieu_de: str, chu_thich: str
    ) -> Path:
        """Lưu hình độc lập với cửa sổ giao diện và giải phóng các trục sau khi ghi."""
        tep = thu_muc_ra / ten
        try:
            hinh.suptitle(tieu_de, fontsize=16, fontweight="bold")
            hinh.supxlabel(chu_thich, fontsize=10, color="#46556a")
            hinh.savefig(tep, dpi=self._dpi)
            return tep
        finally:
            hinh.clear()

    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]:
        """Vẽ và lưu bốn biểu đồ tài chính và hồ sơ GenAI.

        Tham số:
            df: Bảng sạch chứa các chỉ tiêu và nhóm ngành của doanh nghiệp.
            thu_muc_ra: Thư mục đích, được tạo nếu chưa có.

        Trả về:
            Danh sách đường dẫn PNG theo thứ tự H1 đến H4.

        Ngoại lệ:
            ThieuCotError: Khi bảng sạch thiếu cột bắt buộc.
            LoiDuLieuError: Khi bảng sạch rỗng hoặc có khóa hay chỉ tiêu không hợp lệ.
            OSError: Khi không thể tạo thư mục hoặc ghi ảnh.
        """
        nam = self._phan_tich.tinh_chi_so_nam(df)
        dn = self._phan_tich.tinh_thay_doi_doanh_nghiep(nam)
        bang_mau = ["#285891", "#c35423", "#008476", "#8255a7"]
        cac_nganh = sorted(nam["nhom_nganh"].unique())
        mau_nganh = {}
        for i, nganh in enumerate(cac_nganh):
            mau_nganh[nganh] = bang_mau[i % len(bang_mau)]
        nam_cuoi = nam[nam["nam_tai_chinh"] == self._nam_cuoi]
        # Một dòng thiếu hết chỉ tiêu chưa đủ để tính là có báo cáo.
        cac_cot = ["revenue", "capex", "rd", "net_income"]
        co_so_lieu = nam_cuoi.dropna(subset=cac_cot, how="all")
        so_dn = co_so_lieu["cik"].nunique()
        ghi_chu = f"Năm {self._nam_cuoi} có dữ liệu tài chính của {so_dn}/{len(dn)} doanh nghiệp."
        truoc, sau = self._giai_doan
        so_sanh = f"{sau} so với {truoc}"
        thu_muc_ra.mkdir(parents=True, exist_ok=True)

        h1 = self._luu_hinh(
            thu_muc_ra,
            self._ve_dau_tu(nam),
            "h1_capex_rd_theo_nganh.png",
            "Tỷ trọng đầu tư theo nhóm ngành GICS",
            "Mỗi công ty có trọng số bằng nhau. " + ghi_chu,
        )
        h2 = self._luu_hinh(
            thu_muc_ra,
            self._ve_hieu_qua(dn),
            "h2_bien_loi_nhuan_tang_truong.png",
            f"Thay đổi hiệu quả tài chính • {so_sanh}",
            ghi_chu,
        )
        ghi_chu_ho_so = ghi_chu + " Chỉ đếm hồ sơ ở các năm có dòng trong bảng sạch."
        if self._ho_so is not None:
            ghi_chu_ho_so = "Năm cuối chỉ tính đến ngày thu thập hồ sơ EFTS."
        h3 = self._luu_hinh(
            thu_muc_ra,
            self._ve_ho_so(nam, mau_nganh),
            "h3_ho_so_genai_theo_nam.png",
            "Hồ sơ đề cập GenAI theo nhóm ngành GICS",
            ghi_chu_ho_so,
        )
        h4 = self._luu_hinh(
            thu_muc_ra,
            self._ve_tuong_quan(dn, mau_nganh),
            "h4_tuong_quan_genai_dau_tu.png",
            f"Hồ sơ GenAI và thay đổi tỷ trọng CapEx • {so_sanh}",
            ghi_chu,
        )
        return [h1, h2, h3, h4]


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Vẽ bốn biểu đồ từ các kỳ tài chính có trong bảng sạch.

    Tham số:
        df: Bảng dữ liệu đã làm sạch, có số hồ sơ GenAI theo năm và theo doanh nghiệp.
        thu_muc_ra: Thư mục lưu các ảnh PNG.

    Trả về:
        Danh sách bốn đường dẫn ảnh theo thứ tự H1 đến H4.

    Ngoại lệ:
        ThieuCotError: Khi bảng sạch thiếu cột bắt buộc.
        LoiDuLieuError: Khi bảng rỗng hoặc có khóa hay chỉ tiêu không hợp lệ.
        OSError: Khi không thể tạo thư mục hoặc ghi ảnh.
    """
    return BoVeBieuDo().ve_tat_ca(df, Path(thu_muc_ra))
