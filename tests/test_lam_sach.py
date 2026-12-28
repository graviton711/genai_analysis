from pathlib import Path

import pandas as pd
import pytest

from sec_genai.cau_hinh import CauHinh
from sec_genai.lam_sach import BoLamSach, lam_sach, thong_ke_lam_sach
from sec_genai.lop_co_so import LoiDuLieuError, ThieuCotError

THU_MUC_GOC = Path(__file__).resolve().parent.parent
DUONG_DAN_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"
DUONG_DAN_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "mau_hop_nhat_tho.csv"

KHOA_THONG_KE = {
    "gia_tri_thieu",
    "ban_ghi_trung",
    "kieu_sai",
    "danh_muc_chuan_hoa",
}


@pytest.fixture
def cau_hinh() -> CauHinh:
    return CauHinh.tu_yaml(DUONG_DAN_CAU_HINH)


@pytest.fixture
def df_mau() -> pd.DataFrame:
    return pd.read_csv(DUONG_DAN_MAU)


# 1. BoLamSach.__init__ & __repr__
def test_lam_sach_khoi_tao_va_repr(cau_hinh: CauHinh) -> None:
    bo = BoLamSach(cau_hinh)
    assert repr(bo) == "BoLamSach(nam=2018..2026, ky=330..385d)"


# 2. BoLamSach.xu_ly (bất biến df gốc, gọi 2 lần giống nhau, đủ 5 bước)
def test_lam_sach_khong_sua_df_goc_va_goi_2_lan_nhu_nhau(
    cau_hinh: CauHinh, df_mau: pd.DataFrame
) -> None:
    bo = BoLamSach(cau_hinh)
    ban_sao_goc = df_mau.copy(deep=True)

    kq_lan_1 = bo.xu_ly(df_mau)
    bc_lan_1 = bo.bao_cao_gan_nhat

    kq_lan_2 = bo.xu_ly(df_mau)
    bc_lan_2 = bo.bao_cao_gan_nhat

    pd.testing.assert_frame_equal(df_mau, ban_sao_goc)
    pd.testing.assert_frame_equal(kq_lan_1, kq_lan_2)
    assert bc_lan_1 == bc_lan_2


def test_lam_sach_nam_53_tuan_ngay_loi_va_khu_trung(
    cau_hinh: CauHinh, df_mau: pd.DataFrame
) -> None:
    bo = BoLamSach(cau_hinh)
    kq = bo.xu_ly(df_mau)

    assert len(kq) == 12
    assert list(kq.columns) == list(cau_hinh["cot_sach"])
    assert set(kq["chi_tieu"].unique()) == {"revenue", "rd", "capex", "net_income"}

    # Năm 53 tuần (JNJ: 2019-12-30 -> 2021-01-03, dài 370 ngày) được giữ lại
    jnj = kq[kq["symbol"] == "JNJ"]
    assert len(jnj) == 1
    assert int(jnj.iloc[0]["nam_tai_chinh"]) == 2020
    assert jnj.iloc[0]["giai_doan"] == "2018-2022"

    # Dòng sai kiểu (val="khong_hop_le") và ngày lỗi (2199-12-31) của ORCL bị loại
    assert (kq["symbol"] == "ORCL").sum() == 0

    # Khử trùng theo filed sớm nhất (NVDA 2023 giữ 60000)
    nvda_rev = kq[
        (kq["symbol"] == "NVDA")
        & (kq["chi_tieu"] == "revenue")
        & (kq["nam_tai_chinh"] == 2023)
    ]
    assert len(nvda_rev) == 1
    assert float(nvda_rev.iloc[0]["val"]) == pytest.approx(60000.0)

    # Cùng ngày filed thì ưu tiên tag đứng trước (MSFT 2023 giữ 245122)
    msft_rev = kq[
        (kq["symbol"] == "MSFT")
        & (kq["chi_tieu"] == "revenue")
        & (kq["nam_tai_chinh"] == 2023)
    ]
    assert len(msft_rev) == 1
    assert float(msft_rev.iloc[0]["val"]) == pytest.approx(245122.0)


def test_lam_sach_khu_trung_uu_tien_filed_som_nhat_truoc_thu_tu_tag(
    cau_hinh: CauHinh, df_mau: pd.DataFrame
) -> None:
    df = df_mau.copy()
    tag_uu_tien = "RevenueFromContractWithCustomerExcludingAssessedTax"
    tag_thap_hon = "SalesRevenueNet"
    msft_rev = (
        (df["symbol"] == "MSFT")
        & (df["form"] == "10-K")
        & (df["tag"].isin([tag_uu_tien, tag_thap_hon]))
    )
    df.loc[msft_rev & (df["tag"] == tag_uu_tien), "filed"] = "2024-08-15"
    df.loc[msft_rev & (df["tag"] == tag_thap_hon), "filed"] = "2024-07-30"

    kq = BoLamSach(cau_hinh).xu_ly(df)
    ket_qua = kq[
        (kq["symbol"] == "MSFT")
        & (kq["chi_tieu"] == "revenue")
        & (kq["nam_tai_chinh"] == 2023)
    ]
    assert len(ket_qua) == 1
    assert float(ket_qua.iloc[0]["val"]) == pytest.approx(245000.0)


# 3. BoLamSach.bao_cao_gan_nhat (@property chỉ đọc, 4 khóa int)
def test_thong_ke_lam_sach_bao_cao_gan_nhat_la_property_va_du_4_khoa(
    cau_hinh: CauHinh, df_mau: pd.DataFrame
) -> None:
    bo = BoLamSach(cau_hinh)
    bo.xu_ly(df_mau)

    bc = bo.bao_cao_gan_nhat
    assert set(bc.keys()) == KHOA_THONG_KE
    assert all(type(v) is int for v in bc.values())

    with pytest.raises(AttributeError):
        bo.bao_cao_gan_nhat = {}  # type: ignore[misc]


# 4. Hàm vỏ mỏng lam_sach(df) & 3 ca biên bắt buộc
def test_lam_sach_vo_mong_khong_doi_df_va_khong_ghi_tep(
    cau_hinh: CauHinh, df_mau: pd.DataFrame
) -> None:
    ban_sao_goc = df_mau.copy(deep=True)
    tep_truoc = set(Path.cwd().iterdir())

    kq_ham = lam_sach(df_mau)
    kq_lop = BoLamSach(cau_hinh).xu_ly(df_mau)

    pd.testing.assert_frame_equal(df_mau, ban_sao_goc)
    assert set(Path.cwd().iterdir()) == tep_truoc
    pd.testing.assert_frame_equal(kq_ham, kq_lop)


def test_lam_sach_bang_rong() -> None:
    with pytest.raises(LoiDuLieuError):
        lam_sach(pd.DataFrame())


def test_lam_sach_thieu_cot(df_mau: pd.DataFrame) -> None:
    df_thieu = df_mau.drop(columns=["val"])
    with pytest.raises(ThieuCotError):
        lam_sach(df_thieu)


def test_lam_sach_cot_toan_thieu(df_mau: pd.DataFrame) -> None:
    df_toan_nan = df_mau.copy()
    df_toan_nan["val"] = pd.NA
    with pytest.raises(LoiDuLieuError):
        lam_sach(df_toan_nan)


# 5. Hàm vỏ mỏng thong_ke_lam_sach(truoc, sau)
def test_thong_ke_lam_sach_khop_dap_so_tinh_tay(df_mau: pd.DataFrame) -> None:
    ban_sao_truoc = df_mau.copy(deep=True)
    kq = lam_sach(df_mau)
    ban_sao_sau = kq.copy(deep=True)

    tk = thong_ke_lam_sach(truoc=df_mau, sau=kq)

    pd.testing.assert_frame_equal(df_mau, ban_sao_truoc)
    pd.testing.assert_frame_equal(kq, ban_sao_sau)
    assert set(tk.keys()) == KHOA_THONG_KE
    assert all(type(v) is int for v in tk.values())
    assert tk == {
        "gia_tri_thieu": 2,
        "ban_ghi_trung": 2,
        "kieu_sai": 2,
        "danh_muc_chuan_hoa": 18,
    }


def test_bo_lam_sach_tinh_thong_ke_khop_bat_bien(
    df_mau: pd.DataFrame,
) -> None:
    """tinh_thong_ke tren BoLamSach() mac dinh khop dap so tinh tay."""
    tk = BoLamSach().tinh_thong_ke(truoc=df_mau, sau=lam_sach(df_mau))

    assert set(tk.keys()) == KHOA_THONG_KE
    assert tk == {
        "gia_tri_thieu": 2,
        "ban_ghi_trung": 2,
        "kieu_sai": 2,
        "danh_muc_chuan_hoa": 18,
    }


def test_thong_ke_lam_sach_uy_quyen_cho_tinh_thong_ke(
    df_mau: pd.DataFrame, monkeypatch
) -> None:
    """thong_ke_lam_sach chi tao BoLamSach() roi uy quyen tinh_thong_ke."""
    sentinel = {
        "gia_tri_thieu": 11,
        "ban_ghi_trung": 22,
        "kieu_sai": 33,
        "danh_muc_chuan_hoa": 44,
    }

    def _tinh_thong_ke_gia(self, truoc, sau):
        return dict(sentinel)

    monkeypatch.setattr(
        BoLamSach, "tinh_thong_ke", _tinh_thong_ke_gia, raising=False
    )

    assert thong_ke_lam_sach(truoc=df_mau, sau=df_mau) == sentinel


def test_thong_ke_lam_sach_thieu_cot(df_mau: pd.DataFrame) -> None:
    """Nêu rõ cột thiếu khi bảng thô không đủ dữ liệu để tính thống kê."""
    sau = lam_sach(df_mau)
    with pytest.raises(ThieuCotError, match="val"):
        thong_ke_lam_sach(truoc=df_mau.drop(columns="val"), sau=sau)


def test_lam_sach_anh_xa_tag_uu_tien_theo_cau_hinh_khi_cung_filed(cau_hinh, df_mau):
    """Thu tu anh_xa_tag trong cau_hinh.yaml thang khi cung ngay filed."""
    anh_xa = cau_hinh.anh_xa_tag
    assert anh_xa["revenue"][:2] == [
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
    ]
    assert anh_xa["rd"][:2] == [
        "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
        "ResearchAndDevelopmentExpense",
    ]

    dong_msft = df_mau[
        (df_mau["symbol"] == "MSFT")
        & (df_mau["tag"] == "RevenueFromContractWithCustomerExcludingAssessedTax")
        & (df_mau["form"] == "10-K")
    ].iloc[0]
    dong_revenues = dong_msft.copy()
    dong_revenues["tag"] = "Revenues"
    dong_revenues["val"] = 111
    dong_revenue_cc = dong_msft.copy()
    dong_revenue_cc["val"] = 222

    dong_nvda_rd = df_mau[
        (df_mau["symbol"] == "NVDA")
        & (df_mau["tag"] == "ResearchAndDevelopmentExpense")
    ].iloc[0]
    dong_rd_uu_tien = dong_nvda_rd.copy()
    dong_rd_uu_tien["tag"] = (
        "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"
    )
    dong_rd_uu_tien["val"] = 333
    dong_rd_goc = dong_nvda_rd.copy()
    dong_rd_goc["val"] = 444

    df = pd.DataFrame(
        [dong_revenues, dong_revenue_cc, dong_rd_uu_tien, dong_rd_goc]
    )
    kq = BoLamSach(cau_hinh).xu_ly(df)

    rev = kq[(kq["symbol"] == "MSFT") & (kq["chi_tieu"] == "revenue")]
    rd = kq[(kq["symbol"] == "NVDA") & (kq["chi_tieu"] == "rd")]
    assert len(rev) == 1
    assert float(rev.iloc[0]["val"]) == pytest.approx(111)
    assert len(rd) == 1
    assert float(rd.iloc[0]["val"]) == pytest.approx(333)
