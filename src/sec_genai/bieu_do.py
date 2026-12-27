"""Vẽ bốn biểu đồ tài chính và hồ sơ GenAI từ bảng dữ liệu sạch."""

from pathlib import Path
from textwrap import fill

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from .cau_hinh import CauHinh
from .phan_tich import BoPhanTich


class BoVeBieuDo:
    """Xuất biểu đồ PNG theo cấu hình của dự án."""

    def __init__(
        self, cau_hinh: CauHinh | None = None, ho_so: pd.DataFrame | None = None
    ) -> None:
        """Đọc độ phân giải, giai đoạn và giới hạn năm từ cấu hình."""
        if cau_hinh is None:
            cau_hinh = CauHinh.tu_yaml("cau_hinh.yaml")
        self._ho_so = ho_so
        self._phan_tich = BoPhanTich(cau_hinh)
        self._dpi = max(150, cau_hinh["dpi_bieu_do"])
        self._giai_doan = cau_hinh["giai_doan"]
        self._nam_dau = cau_hinh["nam_bat_dau"]
        self._nam_cuoi = cau_hinh["nam_ket_thuc"]

    def __repr__(self) -> str:
        """Trả về độ phân giải dùng khi lưu hình."""
        return f"BoVeBieuDo(dpi={self._dpi})"

    def _ve_dau_tu(self, nam: pd.DataFrame) -> Figure:
        """So sánh tỷ trọng CapEx và R&D trung bình theo ngành và giai đoạn."""
        bang = nam.groupby(["nhom_nganh", "giai_doan"])[["capex_pct", "rd_pct"]].mean()
        hinh = Figure(figsize=(12, 6), layout="constrained")
        truc = hinh.subplots(1, 2)
        for ax, cot, ten in zip(truc, ["capex_pct", "rd_pct"], ["CapEx", "R&D"]):
            ty_le = bang[cot].unstack().reindex(columns=self._giai_doan)
            for ky, mau, lech in zip(self._giai_doan, ["#466692", "#008476"], [-0.2, 0.2]):
                vi_tri = [i + lech for i in range(len(ty_le))]
                ax.bar(vi_tri, ty_le[ky], width=0.38, color=mau, label=ky)
            ax.set_xticks(range(len(ty_le)), [fill(nganh, 15) for nganh in ty_le.index], fontsize=9)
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
        for ax, (cot, ten) in zip(hinh.subplots(1, 2), chi_so):
            bang = dn.dropna(subset=[cot]).sort_values(cot)
            mau = ["#008476" if x >= 0 else "#bd502d" for x in bang[cot]]
            ax.barh(range(len(bang)), bang[cot], color=mau)
            ax.set_yticks(range(len(bang)), bang["symbol"])
            ax.axvline(0, color="#263747", linewidth=0.8)
            ax.set_title(ten)
            ax.set_xlabel("Mức thay đổi (điểm phần trăm)")
            ax.set_ylabel("Mã doanh nghiệp")
        return hinh

    def _ve_ho_so(self, nam: pd.DataFrame, mau_nganh: dict[str, str]) -> Figure:
        """Đếm hồ sơ theo năm nộp, gắn ngành một lần cho mỗi CIK trong mẫu."""
        cac_nam = range(self._nam_dau, self._nam_cuoi + 1)
        if self._ho_so is None:
            # Bảng sạch chỉ chứa các năm có kỳ tài chính tương ứng.
            ho_so = nam.rename(columns={"nam_tai_chinh": "nam_nop"})
            nhan = "Năm nộp hồ sơ có dữ liệu tài chính tương ứng"
        else:
            doanh_nghiep = nam[["cik", "nhom_nganh"]].drop_duplicates()
            ho_so = self._ho_so.merge(doanh_nghiep, on="cik", how="inner", validate="many_to_one")
            nhan = f"Năm nộp hồ sơ SEC EFTS ({len(doanh_nghiep)} doanh nghiệp trong mẫu)"
        bang = ho_so.groupby(["nam_nop", "nhom_nganh"])["so_ho_so_genai_nam"].sum().unstack()
        bang = bang.reindex(index=cac_nam, columns=list(mau_nganh))
        if self._ho_so is not None:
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
            nhom = dn[dn["nhom_nganh"] == nganh]
            ax.scatter(
                nhom["tong_ho_so_genai_23_26"], nhom["delta_capex_pct"],
                color=mau, label=nganh, s=65, alpha=0.8,
            )
        ax.axhline(0, color="#263747", linewidth=0.8)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlabel(f"Số hồ sơ đề cập GenAI ({self._giai_doan[1]})")
        ax.set_ylabel("Thay đổi tỷ trọng CapEx / Doanh thu (điểm phần trăm)")
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, fontsize=9)
        return hinh

    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]:
        """Kiểm tra bảng sạch, lưu bốn hình PNG và trả đường dẫn theo thứ tự h1–h4."""
        nam = self._phan_tich.tinh_chi_so_nam(df)
        dn = self._phan_tich.tinh_thay_doi_doanh_nghiep(nam)
        bang_mau = ["#285891", "#c35423", "#008476", "#8255a7"]
        mau_nganh = dict(zip(sorted(nam["nhom_nganh"].unique()), bang_mau))
        so_dn = nam.loc[nam["nam_tai_chinh"] == self._nam_cuoi, "cik"].nunique()
        ghi_chu = f"Năm {self._nam_cuoi} có dữ liệu tài chính của {so_dn}/{len(dn)} doanh nghiệp."
        truoc, sau = self._giai_doan
        so_sanh = f"{sau} so với {truoc}"
        thu_muc_ra.mkdir(parents=True, exist_ok=True)
        duong_dan = []

        def luu(hinh: Figure, ten: str, tieu_de: str, chu_thich: str = ghi_chu) -> None:
            """Lưu hình độc lập với cửa sổ giao diện và giải phóng các trục sau khi ghi."""
            tep = thu_muc_ra / ten
            try:
                hinh.suptitle(tieu_de, fontsize=16, fontweight="bold")
                hinh.supxlabel(chu_thich, fontsize=10, color="#46556a")
                hinh.savefig(tep, dpi=self._dpi)
                duong_dan.append(tep)
            finally:
                hinh.clear()

        luu(self._ve_dau_tu(nam), "h1_capex_rd_theo_nganh.png", "Tỷ trọng đầu tư theo nhóm ngành GICS")
        luu(self._ve_hieu_qua(dn), "h2_bien_loi_nhuan_tang_truong.png",
            f"Thay đổi hiệu quả tài chính • {so_sanh}")
        luu(
            self._ve_ho_so(nam, mau_nganh), "h3_ho_so_genai_theo_nam.png",
            "Hồ sơ đề cập GenAI theo nhóm ngành GICS",
            "Số hồ sơ tính đến thời điểm thu thập dữ liệu EFTS." if self._ho_so is not None
            else ghi_chu,
        )
        luu(self._ve_tuong_quan(dn, mau_nganh), "h4_tuong_quan_genai_dau_tu.png",
            f"Hồ sơ GenAI và thay đổi tỷ trọng CapEx • {so_sanh}")
        return duong_dan


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Vẽ bốn biểu đồ từ bảng sạch theo cấu hình mặc định của dự án."""
    return BoVeBieuDo().ve_tat_ca(df, Path(thu_muc_ra))
