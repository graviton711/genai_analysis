from pathlib import Path

import pandas as pd
import pytest

from sec_genai.lop_co_so import LoiDuLieuError, ThieuCotError
from sec_genai.phan_tich import BoPhanTich, tong_hop, tra_loi_cau_hoi

DUONG_DAN_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "mau_du_lieu_sach.csv"


@pytest.fixture
def df_mau() -> pd.DataFrame:
    """Đọc bảng sạch mẫu và giữ các số 0 đầu mã CIK."""
    return pd.read_csv(DUONG_DAN_MAU, dtype={"cik": str})


def test_chi_so_nam_nvda(df_mau: pd.DataFrame) -> None:
    """Kiểm tra mỗi doanh nghiệp có một dòng mỗi năm và đối chiếu các chỉ số của NVDA."""
    nam = BoPhanTich().tinh_chi_so_nam(df_mau)
    assert not nam.duplicated(["cik", "nam_tai_chinh"]).any()
    nvda = nam[nam["symbol"] == "NVDA"].set_index("nam_tai_chinh")
    assert nvda.loc[2021, "capex_pct"] == pytest.approx(1128 / 16675 * 100)
    assert nvda.loc[2021, "rd_pct"] == pytest.approx(3924 / 16675 * 100)
    assert nvda.loc[2021, "bien_ln_pct"] == pytest.approx(4332 / 16675 * 100)
    assert pd.isna(nvda.loc[2021, "tang_truong_dt_pct"])
    assert nvda.loc[2022, "tang_truong_dt_pct"] == pytest.approx((26914 / 16675 - 1) * 100)


def test_khong_tinh_tang_truong_khi_thieu_nam_lien_truoc(df_mau: pd.DataFrame) -> None:
    """Kiểm tra tăng trưởng doanh thu là NaN khi thiếu năm liền trước."""
    df = df_mau[df_mau["nam_tai_chinh"] != 2022]
    nam = BoPhanTich().tinh_chi_so_nam(df)
    nam_2023 = nam[nam["nam_tai_chinh"] == 2023]
    assert nam_2023["tang_truong_dt_pct"].isna().all()


def test_chenh_lech_capex_theo_diem_phan_tram(df_mau: pd.DataFrame) -> None:
    """Đối chiếu chênh lệch tỷ trọng CapEx giữa hai kỳ theo điểm phần trăm."""
    bo = BoPhanTich()
    nam = bo.tinh_chi_so_nam(df_mau)
    dn = bo.tinh_thay_doi_doanh_nghiep(nam).set_index("symbol")
    assert dn.index.is_unique
    truoc = (1128 / 16675 + 976 / 26914) / 2
    sau = (1833 / 26974 + 1069 / 60922) / 2
    assert dn.loc["NVDA", "delta_capex_pct"] == pytest.approx((sau - truoc) * 100)


def test_tong_hop_theo_nganh_va_giai_doan(df_mau: pd.DataFrame) -> None:
    """Đối chiếu ba thống kê của tỷ trọng CapEx theo ngành và giai đoạn."""
    bang = tong_hop(df=df_mau, theo=["nhom_nganh", "giai_doan"])
    assert len(bang) == 8
    nvda = df_mau[df_mau["symbol"] == "NVDA"]
    nganh = nvda["nhom_nganh"].iloc[0]
    dung_nganh = bang["nhom_nganh"] == nganh
    dung_ky = bang["giai_doan"] == "2018-2022"
    dong = bang[dung_nganh & dung_ky].iloc[0]
    nam_2021 = 1128 / 16675 * 100
    nam_2022 = 976 / 26914 * 100
    assert dong["capex_pct_mean"] == pytest.approx((nam_2021 + nam_2022) / 2)
    assert dong["capex_pct_median"] == pytest.approx((nam_2021 + nam_2022) / 2)
    assert dong["capex_pct_std"] == pytest.approx(abs(nam_2021 - nam_2022) / 2**0.5)


def test_tra_loi_cau_hoi_dem_ho_so_mot_lan_moi_doanh_nghiep(df_mau: pd.DataFrame) -> None:
    """Kiểm tra mỗi doanh nghiệp chỉ góp một lần vào tổng hồ sơ GenAI, thứ hạng và tương quan."""
    kq = tra_loi_cau_hoi(df=df_mau)
    assert kq["tong_ho_so_genai_2023_2026"] == 23 + 7 + 10 + 2
    assert kq["dn_nhac_genai_nhieu_nhat"] == "NVDA"
    assert kq["dn_tang_capex_manh_nhat"] == "MSFT"
    assert kq["tuong_quan_pearson_capex"] == pytest.approx(-0.63280828)
    assert kq["tuong_quan_spearman_capex"] == pytest.approx(-0.8)
    assert kq["tuong_quan_pearson_rd"] == pytest.approx(-0.79258669)
    assert kq["tuong_quan_spearman_rd"] == pytest.approx(-0.8)


def test_tra_loi_cau_hoi_thieu_rd_van_dem_ho_so(df_mau: pd.DataFrame) -> None:
    """Doanh nghiệp thiếu R&D vẫn góp hồ sơ vào tổng và được loại khi tính tương quan R&D."""
    la_meta = df_mau["symbol"] == "META"
    la_rd = df_mau["chi_tieu"] == "rd"
    df = df_mau[~(la_meta & la_rd)]
    bo = BoPhanTich()
    nam = bo.tinh_chi_so_nam(df)
    dn = bo.tinh_thay_doi_doanh_nghiep(nam).set_index("symbol")
    assert pd.isna(dn.loc["META", "delta_rd_pct"])
    kq = tra_loi_cau_hoi(df)
    assert kq["tong_ho_so_genai_2023_2026"] == 42
    assert kq["delta_rd_tb_dpt"] == pytest.approx(dn["delta_rd_pct"].mean())
    assert kq["so_dn_tuong_quan_capex"] == 4
    assert kq["so_dn_tuong_quan_rd"] == 3
    # JNJ, MSFT, NVDA có số hồ sơ tăng dần và chênh lệch R&D giảm dần.
    assert kq["tuong_quan_spearman_rd"] == pytest.approx(-1.0)


def test_tra_loi_cau_hoi_bang_rong(df_mau: pd.DataFrame) -> None:
    """Kiểm tra bảng sạch rỗng gây ra LoiDuLieuError."""
    with pytest.raises(LoiDuLieuError):
        tra_loi_cau_hoi(df_mau.iloc[:0])


def test_tra_loi_cau_hoi_thieu_cot_du_lieu_sach(df_mau: pd.DataFrame) -> None:
    """Kiểm tra ThieuCotError nêu rõ cột val bị thiếu trong bảng sạch."""
    with pytest.raises(ThieuCotError, match="val"):
        tra_loi_cau_hoi(df_mau.drop(columns="val"))


def test_tong_hop_thieu_cot_nhom(df_mau: pd.DataFrame) -> None:
    """Kiểm tra ThieuCotError nêu rõ tên cột nhóm không tồn tại."""
    with pytest.raises(ThieuCotError, match="nganh_sai"):
        tong_hop(df_mau, ["nganh_sai"])


def test_tong_hop_cot_toan_thieu(df_mau: pd.DataFrame) -> None:
    """Báo lỗi khi toàn bộ chỉ tiêu thiếu giá trị."""
    with pytest.raises(LoiDuLieuError, match="val"):
        tong_hop(df_mau.assign(val=pd.NA), ["nhom_nganh"])


def test_tra_loi_cau_hoi_thay_doi_manh_nhat(df_mau: pd.DataFrame) -> None:
    """Mức giảm lớn hơn mức tăng phải được chọn và giữ dấu âm."""
    # Mỗi chỉ tiêu giảm từ 90% xuống 0% ở NVDA, tăng từ 0% lên 10% ở các mã khác.
    df = df_mau.copy()
    df["val"] = 0.0
    df.loc[df["chi_tieu"] == "revenue", "val"] = 100.0
    la_nvda = df["symbol"] == "NVDA"
    ky_truoc = df["giai_doan"] == "2018-2022"
    ky_sau = df["giai_doan"] == "2023-2026"
    ma_khac = df["symbol"] != "NVDA"
    for cot in ["capex", "rd", "net_income"]:
        la_chi_tieu = df["chi_tieu"] == cot
        df.loc[la_chi_tieu & la_nvda & ky_truoc, "val"] = 90.0
        df.loc[la_chi_tieu & ma_khac & ky_sau, "val"] = 10.0

    kq = tra_loi_cau_hoi(df)
    for ten in ["capex", "rd", "bien_ln"]:
        manh_nhat = kq["dn_thay_doi_manh_nhat"][ten]
        assert manh_nhat["symbol"] == "NVDA"
        assert manh_nhat["thay_doi_dpt"] == pytest.approx(-90)


def test_tra_loi_cau_hoi_ho_so_binh_quan_theo_nganh(df_mau: pd.DataFrame) -> None:
    """Hai nhóm khác số doanh nghiệp để phân biệt tỷ số trung bình với tỷ số tổng."""
    df = df_mau.copy()
    df["nhom_nganh"] = "A"
    df.loc[df["symbol"] == "META", "nhom_nganh"] = "B"
    kq = tra_loi_cau_hoi(df)
    so_lieu = kq["ho_so_genai_theo_nganh"]
    assert so_lieu["theo_nganh"]["A"]["so_dn_co_du_lieu"] == 3
    assert so_lieu["theo_nganh"]["A"]["tong_ho_so"] == 32
    assert so_lieu["theo_nganh"]["A"]["ho_so_trung_binh_moi_dn"] == pytest.approx(32 / 3)
    assert so_lieu["nganh_cao_nhat"] == "A"
    assert so_lieu["nganh_thap_nhat"] == "B"
    assert so_lieu["ty_so_cao_nhat_tren_thap_nhat"] == pytest.approx((32 / 3) / 10)


def test_tra_loi_cau_hoi_nganh_khong_co_ho_so(df_mau: pd.DataFrame) -> None:
    """Tỷ số không xác định nếu nhóm thấp nhất có trung bình bằng 0."""
    df = df_mau.copy()
    df.loc[df["symbol"] == "META", "tong_ho_so_genai_23_26"] = 0
    kq = tra_loi_cau_hoi(df)
    assert kq["ho_so_genai_theo_nganh"]["ty_so_cao_nhat_tren_thap_nhat"] is None
