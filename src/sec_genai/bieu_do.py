"""Vẽ bốn biểu đồ tài chính và hồ sơ GenAI từ bảng dữ liệu sạch."""

from pathlib import Path
from textwrap import fill

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from .cau_hinh import CauHinh
from .lop_co_so import LoiCauHinhError, LoiDuLieuError, ThieuCotError
from .phan_tich import BoPhanTich

DUONG_DAN_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"

_MAU_NGANH = ["#285891", "#c35423", "#008476", "#8255a7"]


class BoVeBieuDo:
    """Xuất biểu đồ PNG theo cấu hình của dự án.

    Tham số:
        cau_hinh: Cấu hình dự án; khi không được truyền, bộ vẽ tự đọc
            cau_hinh.yaml ở gốc kho theo vị trí tệp này.
        ho_so: Bảng EFTS theo cik và nam_nop dùng cho H3, hoặc None để
            H3 chỉ đếm hồ sơ ở các năm có dữ liệu tài chính tương ứng.

    Trả về:
        Thể hiện BoVeBieuDo giữ cấu hình, nguồn hồ sơ và độ phân giải
        để vẽ bốn biểu đồ khi gọi `ve_tat_ca`.

    Ngoại lệ:
        LoiCauHinhError: Khi cấu hình mặc định thiếu khóa bắt buộc.
    """

    def __init__(
        self, cau_hinh: CauHinh | None = None, ho_so: pd.DataFrame | None = None
    ) -> None:
        """Chuẩn bị cấu hình và nguồn hồ sơ cho biểu đồ theo năm.

        Tham số:
            cau_hinh: Cấu hình dự án, mặc định đọc cau_hinh.yaml ở gốc kho
                theo vị trí tệp này, không phụ thuộc thư mục làm việc.
            ho_so: Bảng EFTS theo cik và nam_nop. Khi thiếu bảng này, H3 chỉ
                tính hồ sơ của các năm có dữ liệu tài chính tương ứng.

        Trả về:
            Không có giá trị trả về.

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
        self._so_dn_hang_dau = int(cau_hinh["so_dn_hang_dau_do_ben_vung"])
        ten_hinh = cau_hinh["ten_hinh"]
        if not isinstance(ten_hinh, dict):
            raise LoiCauHinhError("Khoa 'ten_hinh' phai la bang anh xa")
        self._ten_hinh = {}
        for khoa in ("h1", "h2", "h3", "h4"):
            if khoa not in ten_hinh:
                raise LoiCauHinhError(
                    f"Khoa 'ten_hinh' thieu khoa con '{khoa}'"
                )
            self._ten_hinh[khoa] = str(ten_hinh[khoa])

    def __repr__(self) -> str:
        """Mô tả độ phân giải dùng khi xuất ảnh.

        Trả về:
            Chuỗi biểu diễn bộ vẽ kèm số dpi.
        """
        return f"BoVeBieuDo(dpi={self._dpi})"

    def _ve_dau_tu(self, nam: pd.DataFrame) -> Figure:
        """So sánh tỷ trọng CapEx và R&D trung bình theo ngành và giai đoạn.

        Tham số:
            nam: Bảng chỉ số năm của các doanh nghiệp trong mẫu.

        Trả về:
            Figure hai panel dùng đúng trung bình đã tính cho bảng CSV.
        """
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

    @staticmethod
    def _dinh_dang_so_vi(gia_tri: float, so_thap_phan: int = 2) -> str:
        """Định dạng số theo kiểu tiếng Việt với dấu phẩy thập phân.

        Tham số:
            gia_tri: Giá trị cần định dạng.
            so_thap_phan: Số chữ số sau dấu phẩy.

        Trả về:
            Chuỗi số có dấu phẩy thập phân, ví dụ ``87,74``.
        """
        return f"{gia_tri:.{so_thap_phan}f}".replace(".", ",")

    def _ve_hieu_qua(
        self, dn: pd.DataFrame, mau_nganh: dict[str, str] | None = None
    ) -> Figure:
        """Xếp hạng doanh nghiệp theo thay đổi biên lợi nhuận ròng trong một panel.

        Chỉ vẽ chênh lệch biên lợi nhuận ròng (kỳ sau trừ kỳ trước), sắp xếp
        tăng dần từ dưới lên trên, thanh tô màu theo nhóm ngành kèm chú giải
        nhóm. Ba doanh nghiệp có chênh lệch lớn nhất và hai doanh nghiệp có
        chênh lệch nhỏ nhất được chú thích thêm giá trị (điểm phần trăm) ở
        đầu thanh, mỗi doanh nghiệp tối đa một chú thích. Trục ngang không
        cắt thanh: giới hạn trục luôn bao trọn giá trị nhỏ nhất/lớn nhất,
        chỉ mở rộng thêm để chữ chú thích không tràn khỏi hình.

        Tham số:
            dn: Bảng mỗi doanh nghiệp một dòng với ``delta_bien_ln_pct``,
                ``symbol`` và ``nhom_nganh``.
            mau_nganh: Ánh xạ nhóm ngành sang màu, dùng chung với H1/H3/H4.
                Khi thiếu, màu được gán theo thứ tự tên nhóm đã sắp xếp.

        Trả về:
            Figure một panel đủ rộng cho mọi nhãn doanh nghiệp có dữ liệu.
        """
        bang = dn.dropna(subset=["delta_bien_ln_pct"]).sort_values("delta_bien_ln_pct")
        chieu_cao = max(5.0, min(9.5, len(bang) * 0.35 + 1.5))
        hinh = Figure(figsize=(12, chieu_cao), layout="constrained")
        ax = hinh.subplots()
        if bang.empty:
            ax.text(
                0.5, 0.5, "Thiếu dữ liệu biên lợi nhuận ròng",
                transform=ax.transAxes, ha="center",
            )
            ax.set_title("Biên lợi nhuận ròng")
            ax.set_xlabel("Mức thay đổi (điểm phần trăm)")
            ax.set_ylabel("Mã doanh nghiệp")
            return hinh

        cac_nganh = sorted(bang["nhom_nganh"].dropna().unique())
        mau_theo_nganh = dict(mau_nganh) if mau_nganh else {}
        for i, nganh in enumerate(cac_nganh):
            mau_theo_nganh.setdefault(nganh, _MAU_NGANH[i % len(_MAU_NGANH)])
        mau = [mau_theo_nganh.get(nganh, _MAU_NGANH[0]) for nganh in bang["nhom_nganh"]]
        ax.barh(range(len(bang)), bang["delta_bien_ln_pct"], color=mau)
        ax.set_yticks(range(len(bang)), bang["symbol"])
        ax.axvline(0, color="#263747", linewidth=0.8)
        ax.set_xlabel("Mức thay đổi (điểm phần trăm)")
        ax.set_ylabel("Mã doanh nghiệp")
        handles = [
            Patch(color=mau_theo_nganh[nganh], label=nganh) for nganh in cac_nganh
        ]
        if handles:
            ax.legend(
                handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1),
                ncols=2, fontsize=9,
            )

        # Mở rộng trục ngang (không cắt ở hai đầu dữ liệu) để chữ chú thích
        # ở đầu các thanh dài nhất còn nằm trọn trong khung hình.
        gia_tri = bang["delta_bien_ln_pct"]
        khoang = float(gia_tri.max() - gia_tri.min()) or 1.0
        ax.set_xlim(float(gia_tri.min()) - 0.16 * khoang, float(gia_tri.max()) + 0.16 * khoang)

        vi_tri_theo_ma = {str(ma): i for i, ma in enumerate(bang["symbol"])}
        cac_ma_chu_thich: list[str] = []
        # bang đã sắp tăng dần: cuối bảng là lớn nhất, đầu bảng nhỏ nhất.
        cac_vi_tri = list(range(max(len(bang) - 3, 0), len(bang)))
        cac_vi_tri += list(range(min(2, len(bang))))
        for vi_tri in cac_vi_tri:
            ma_goc = str(bang.iloc[vi_tri]["symbol"])
            if ma_goc not in cac_ma_chu_thich:
                cac_ma_chu_thich.append(ma_goc)
        for ma in cac_ma_chu_thich:
            if ma not in vi_tri_theo_ma:
                continue
            i = vi_tri_theo_ma[ma]
            gia_tri_ma = float(bang.iloc[i]["delta_bien_ln_pct"])
            dau = "+" if gia_tri_ma > 0 else ""
            nhan = f"{ma} ({dau}{self._dinh_dang_so_vi(gia_tri_ma)})"
            if gia_tri_ma >= 0:
                ax.annotate(
                    nhan, xy=(gia_tri_ma, i), xytext=(4, 0),
                    textcoords="offset points", ha="left", va="center",
                    fontsize=9, fontweight="bold",
                )
            else:
                ax.annotate(
                    nhan, xy=(gia_tri_ma, i), xytext=(-4, 0),
                    textcoords="offset points", ha="right", va="center",
                    fontsize=9, fontweight="bold",
                )
        return hinh

    def _kiem_tra_efts(self) -> None:
        """Kiểm tra bảng đếm hồ sơ theo doanh nghiệp và năm nộp.

        Trả về:
            Không có giá trị trả về.

        Ngoại lệ:
            ThieuCotError: Khi bảng EFTS thiếu cột bắt buộc.
            LoiDuLieuError: Khi bảng có giá trị thiếu, khóa trùng hoặc
                số hồ sơ âm hay không nguyên.
        """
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
        """Đếm hồ sơ theo năm nộp, gắn ngành một lần cho mỗi CIK trong mẫu.

        Tham số:
            nam: Bảng chỉ số năm của các doanh nghiệp trong mẫu.
            mau_nganh: Ánh xạ nhóm ngành sang màu dùng cho các đường.

        Trả về:
            Figure đếm hồ sơ GenAI theo năm nộp ở từng nhóm ngành.

        Năm cuối của trục (``nam_ket_thuc``) chỉ tính đến ngày thu thập hồ
        sơ nên đoạn nối tới năm đó được vẽ nét đứt với marker rỗng ở điểm
        cuối, kèm chú thích ngay trên hình; số liệu năm cuối vẫn giữ nguyên
        như đếm từ EFTS/bảng sạch.
        """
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
        cac_nam_list = list(bang.index)
        for nganh, mau in mau_nganh.items():
            if len(cac_nam_list) >= 2:
                # Đoạn cuối (năm cuối của trục) là năm chưa đủ dữ liệu:
                # vẽ nét đứt và điểm cuối rỗng để không đọc như năm trọn vẹn.
                ax.plot(
                    cac_nam_list[:-1], bang[nganh].iloc[:-1],
                    marker="o", color=mau, label=nganh,
                )
                ax.plot(
                    cac_nam_list[-2:], bang[nganh].iloc[-2:],
                    linestyle="--", color=mau,
                )
                ax.plot(
                    cac_nam_list[-1:], bang[nganh].iloc[-1:],
                    marker="o", markerfacecolor="none", markeredgecolor=mau,
                    markeredgewidth=1.5, markersize=8, linestyle="None",
                )
            else:
                ax.plot(bang.index, bang[nganh], marker="o", color=mau, label=nganh)
        ax.text(
            0.02, 0.96,
            f"Năm cuối ({self._nam_cuoi}) chỉ tính đến ngày thu thập hồ sơ",
            transform=ax.transAxes, ha="left", va="top", fontsize=9,
            style="italic", color="#46556a",
            bbox={
                "boxstyle": "round,pad=0.3", "facecolor": "white",
                "alpha": 0.8, "edgecolor": "none",
            },
        )
        ax.set_xticks(cac_nam)
        ax.set_xlabel(nhan)
        ax.set_ylabel("Số hồ sơ đề cập GenAI")
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_ylim(bottom=0)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, fontsize=9)
        return hinh

    def _ve_tuong_quan(self, dn: pd.DataFrame, mau_nganh: dict[str, str]) -> Figure:
        """Đối chiếu tổng hồ sơ GenAI với thay đổi tỷ trọng CapEx từng doanh nghiệp.

        Tham số:
            dn: Bảng mỗi doanh nghiệp một dòng với tổng hồ sơ GenAI,
                chênh lệch CapEx, chênh lệch biên lợi nhuận và nhóm ngành.
            mau_nganh: Ánh xạ nhóm ngành sang màu dùng để tô điểm.

        Trả về:
            Figure mỗi điểm là một doanh nghiệp đủ cả hai giá trị, tô màu
            theo nhóm ngành; trục không cắt.

        Hình có đường hồi quy tuyến tính (OLS) trên đúng các cặp đó, chữ
        ghi Pearson/Spearman tính từ dữ liệu kèm cỡ mẫu, chú thích tối đa
        năm doanh nghiệp được chọn động theo dữ liệu và chú thích số
        doanh nghiệp có 0 hồ sơ gần trục tung. Các doanh nghiệp được chú
        thích là các mã có nhiều hồ sơ nhất và chênh lệch CapEx lớn nhất
        (số mã lấy từ ``so_dn_hang_dau_do_ben_vung`` trong cấu hình) và mã
        có chênh lệch biên lợi nhuận lớn nhất, sau khi khử trùng. Các điểm
        có 0 hồ sơ được vẽ chồng marker hình thoi viền
        đậm lên trên để không bị chồng lấp khó thấy dọc trục x=0.
        """
        hinh = Figure(figsize=(11, 6), layout="constrained")
        ax = hinh.subplots()
        bang_cap_du_lieu = dn.dropna(
            subset=["tong_ho_so_genai_23_26", "delta_capex_pct"]
        )
        for nganh, mau in mau_nganh.items():
            nhom = bang_cap_du_lieu[bang_cap_du_lieu["nhom_nganh"] == nganh]
            if nhom.empty:
                continue
            ax.scatter(
                nhom["tong_ho_so_genai_23_26"], nhom["delta_capex_pct"],
                color=mau, label=nganh, s=65, alpha=0.8,
            )
        co_du_lieu = not bang_cap_du_lieu.empty
        if co_du_lieu:
            # Điểm 0 hồ sơ: marker hình thoi viền đậm chồng lên điểm tròn của nhóm.
            khong_ho_so = bang_cap_du_lieu[
                bang_cap_du_lieu["tong_ho_so_genai_23_26"] == 0
            ]
            for nganh, mau in mau_nganh.items():
                nhom = khong_ho_so[khong_ho_so["nhom_nganh"] == nganh]
                if nhom.empty:
                    continue
                ax.scatter(
                    nhom["tong_ho_so_genai_23_26"], nhom["delta_capex_pct"],
                    color=mau, marker="D", s=95, alpha=0.9,
                    edgecolors="#263747", linewidths=1.2,
                )
            # Đường hồi quy tuyến tính trên các cặp đủ dữ liệu.
            x = bang_cap_du_lieu["tong_ho_so_genai_23_26"].to_numpy(dtype=float)
            y = bang_cap_du_lieu["delta_capex_pct"].to_numpy(dtype=float)
            if len(bang_cap_du_lieu) >= 2 and np.var(x) > 0:
                he_so, chan = np.polyfit(x, y, 1)
                ax.plot(
                    [x.min(), x.max()], [he_so * x.min() + chan, he_so * x.max() + chan],
                    color="#263747", linestyle="--", linewidth=1.2,
                    label="Hồi quy tuyến tính",
                )
            so_cap_du_lieu, pearson, spearman = self._phan_tich._tinh_tuong_quan(
                dn, "delta_capex_pct"
            )
            if pearson is None or spearman is None or pd.isna(pearson) or pd.isna(spearman):
                noi_dung = f"Pearson/Spearman: không xác định (n = {so_cap_du_lieu})"
            else:
                noi_dung = (
                    f"Pearson r = {self._dinh_dang_so_vi(float(pearson), 3)}; "
                    f"Spearman ρ = {self._dinh_dang_so_vi(float(spearman), 3)} "
                    f"(n = {so_cap_du_lieu})"
                )
            ax.text(
                0.98, 0.97, noi_dung, transform=ax.transAxes,
                ha="right", va="top", fontsize=10,
                bbox={
                    "boxstyle": "round,pad=0.35", "facecolor": "white",
                    "alpha": 0.85, "edgecolor": "#263747",
                },
            )
            # Chọn chú thích động từ dữ liệu rồi khử trùng, tối đa năm mã.
            cac_ma_chu_thich: list[str] = []

            def _them_ma(ma: object) -> None:
                """Thêm mã chú thích nếu hợp lệ và chưa có trong danh sách.

                Tham số:
                    ma: Mã doanh nghiệp đọc từ bảng dữ liệu.

                Trả về:
                    Không có giá trị trả về.
                """
                ma_chuoi = str(ma)
                if ma_chuoi not in cac_ma_chu_thich:
                    cac_ma_chu_thich.append(ma_chuoi)

            for ma in bang_cap_du_lieu.nlargest(
                self._so_dn_hang_dau, "tong_ho_so_genai_23_26"
            )["symbol"]:
                _them_ma(ma)
            for ma in bang_cap_du_lieu.nlargest(
                self._so_dn_hang_dau, "delta_capex_pct"
            )["symbol"]:
                _them_ma(ma)
            if "delta_bien_ln_pct" in dn.columns:
                co_bien = dn.dropna(subset=["delta_bien_ln_pct", "symbol"])
                if not co_bien.empty:
                    _them_ma(co_bien.nlargest(1, "delta_bien_ln_pct")
                             .iloc[0]["symbol"])
            cac_ma_chu_thich = [
                ma for ma in cac_ma_chu_thich
                if ma in set(bang_cap_du_lieu["symbol"].astype(str))
            ]
            theo_ma = bang_cap_du_lieu.drop_duplicates("symbol").set_index("symbol")
            x_lon_nhat = float(bang_cap_du_lieu["tong_ho_so_genai_23_26"].max())
            y_lon_nhat = float(bang_cap_du_lieu["delta_capex_pct"].max())
            y_trung_vi = float(bang_cap_du_lieu["delta_capex_pct"].median())
            for ma in cac_ma_chu_thich:
                if ma not in theo_ma.index:
                    continue
                dong = theo_ma.loc[ma]
                diem_x = float(dong["tong_ho_so_genai_23_26"])
                diem_y = float(dong["delta_capex_pct"])
                dx, ha = (-6, "right") if diem_x >= x_lon_nhat else (6, "left")
                dy = -10 if diem_y >= y_lon_nhat or diem_y < y_trung_vi else 6
                ax.annotate(
                    ma,
                    xy=(diem_x, diem_y),
                    xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                    fontsize=9, fontweight="bold",
                    arrowprops={"arrowstyle": "-", "color": "#46556a", "linewidth": 0.8},
                )
            so_khong = int((dn["tong_ho_so_genai_23_26"] == 0).sum())
            ax.annotate(
                f"{so_khong} doanh nghiệp có 0 hồ sơ",
                xy=(0, 0), xytext=(8, -14), textcoords="offset points",
                ha="left", va="top", fontsize=9, style="italic", color="#46556a",
                arrowprops={"arrowstyle": "-", "color": "#46556a", "linewidth": 0.8},
            )
        if not ax.collections:
            ax.text(
                0.5, 0.5, "Thiếu cặp dữ liệu để tính tương quan",
                transform=ax.transAxes, ha="center",
            )
        ax.axhline(0, color="#263747", linewidth=0.8)
        ax.axvline(0, color="#263747", linewidth=0.8)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlabel(f"Số hồ sơ đề cập GenAI ({self._giai_doan[1]})")
        ax.set_ylabel("Thay đổi tỷ trọng CapEx / Doanh thu (điểm phần trăm)")
        if ax.collections:
            ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, fontsize=9)
        return hinh

    def _luu_hinh(
        self, thu_muc_ra: Path, hinh: Figure, ten: str, tieu_de: str, chu_thich: str
    ) -> Path:
        """Lưu hình độc lập với cửa sổ giao diện và giải phóng trục sau ghi.

        Tham số:
            thu_muc_ra: Thư mục đích chứa ảnh PNG.
            hinh: Figure cần thêm tiêu đề và lưu.
            ten: Tên tệp ảnh trong thư mục đích.
            tieu_de: Tiêu đề chính đặt trên hình.
            chu_thich: Chú thích đặt dưới hình.

        Trả về:
            Đường dẫn tệp ảnh đã ghi.

        Ngoại lệ:
            OSError: Khi không thể ghi tệp ảnh vào thư mục đích.
        """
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
        cac_nganh = sorted(nam["nhom_nganh"].unique())
        mau_nganh = {}
        for i, nganh in enumerate(cac_nganh):
            mau_nganh[nganh] = _MAU_NGANH[i % len(_MAU_NGANH)]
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
            self._ten_hinh["h1"],
            "Tỷ trọng đầu tư theo nhóm ngành GICS",
            "Mỗi công ty có trọng số bằng nhau. " + ghi_chu,
        )
        h2 = self._luu_hinh(
            thu_muc_ra,
            self._ve_hieu_qua(dn, mau_nganh),
            self._ten_hinh["h2"],
            f"Thay đổi biên lợi nhuận ròng • {so_sanh}",
            ghi_chu,
        )
        ghi_chu_ho_so = ghi_chu + " Chỉ đếm hồ sơ ở các năm có dòng trong bảng sạch."
        if self._ho_so is not None:
            ghi_chu_ho_so = "Năm cuối chỉ tính đến ngày thu thập hồ sơ EFTS."
        h3 = self._luu_hinh(
            thu_muc_ra,
            self._ve_ho_so(nam, mau_nganh),
            self._ten_hinh["h3"],
            "Hồ sơ đề cập GenAI theo nhóm ngành GICS",
            ghi_chu_ho_so,
        )
        h4 = self._luu_hinh(
            thu_muc_ra,
            self._ve_tuong_quan(dn, mau_nganh),
            self._ten_hinh["h4"],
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
