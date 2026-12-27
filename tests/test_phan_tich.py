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
    # Chỉ có NVDA trong nhóm nên không tính được độ lệch chuẩn mẫu.
    assert pd.isna(dong["capex_pct_std"])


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


def test_ho_so_mau_thuan_trong_cung_cong_ty(df_mau):
    df_mau.loc[0, "tong_ho_so_genai_23_26"] = 999
    with pytest.raises(LoiDuLieuError, match="tong_ho_so"):
        tra_loi_cau_hoi(df_mau)


def test_thieu_ho_so_o_dong_dau(df_mau):
    # Đổi thứ tự chỉ tiêu không được làm mất tổng đã biết.
    df_mau.loc[0, "tong_ho_so_genai_23_26"] = pd.NA
    ket_qua = tra_loi_cau_hoi(df_mau)
    assert ket_qua["tong_ho_so_genai_2023_2026"] == 42


def test_thieu_toan_bo_ho_so(df_mau):
    df_mau["tong_ho_so_genai_23_26"] = pd.NA
    ket_qua = tra_loi_cau_hoi(df_mau)
    assert ket_qua["tong_ho_so_genai_2023_2026"] is None
    assert ket_qua["so_dn_tuong_quan_capex"] == 0
    assert ket_qua["tuong_quan_spearman_capex"] is None


def test_tat_ca_deu_giam_capex(df_mau):
    la_capex = df_mau["chi_tieu"] == "capex"
    ky_sau = df_mau["nam_tai_chinh"] >= 2023
    df_mau.loc[la_capex & ky_sau, "val"] = 0
    ket_qua = tra_loi_cau_hoi(df_mau)
    assert ket_qua["dn_tang_capex_manh_nhat"] is None
    assert ket_qua["nganh_tang_capex_manh_nhat"] is None
    assert ket_qua["dn_thay_doi_manh_nhat"]["capex"]["thay_doi_dpt"] < 0


def test_nhan_ky_sai(df_mau):
    df_mau.loc[0, "giai_doan"] = "2023-2026"
    with pytest.raises(LoiDuLieuError, match="giai_doan"):
        tra_loi_cau_hoi(df_mau)


def test_trung_binh_nganh_moi_cong_ty_mot_lan(df_mau):
    # NVDA có ít năm hơn nhưng vẫn chiếm một nửa trọng số của ngành.
    giu_nvda = (df_mau["symbol"] == "NVDA") & (df_mau["nam_tai_chinh"] != 2022)
    giu_msft = df_mau["symbol"] == "MSFT"
    bang = df_mau[giu_nvda | giu_msft].copy()
    bang["nhom_nganh"] = "A"
    bang.loc[bang["chi_tieu"] == "revenue", "val"] = 100
    la_capex = bang["chi_tieu"] == "capex"
    ky_sau = bang["nam_tai_chinh"] >= 2023
    bang.loc[la_capex, "val"] = 0
    bang.loc[la_capex & ky_sau & (bang["symbol"] == "NVDA"), "val"] = 20
    bang.loc[bang["chi_tieu"] == "rd", "val"] = pd.NA
    # Kỳ trước NVDA có một năm, MSFT có hai năm. Mỗi công ty vẫn góp 50%.
    la_msft = bang["symbol"] == "MSFT"
    bang.loc[la_capex & la_msft & ~ky_sau, "val"] = 4
    thong_ke = tong_hop(bang, ["nhom_nganh", "giai_doan"])
    theo_ky = thong_ke.set_index("giai_doan")
    truoc = theo_ky.loc["2018-2022", "capex_pct_mean"]
    sau = theo_ky.loc["2023-2026", "capex_pct_mean"]
    assert truoc == pytest.approx(2)
    assert sau == pytest.approx(10)

    ket_qua = tra_loi_cau_hoi(bang)
    nganh = ket_qua["thay_doi_theo_nganh"]["A"]
    assert nganh["delta_capex_tb_dpt"] == pytest.approx(sau - truoc)
    assert nganh["so_dn_rd"] == 0
    assert nganh["delta_rd_tb_dpt"] is None


def test_spearman_dong_hang_va_thieu_cap():
    # Hạng hồ sơ là 1.5, 1.5, 3. Hạng thay đổi là 1, 2, 3.
    bang = pd.DataFrame({
        "tong_ho_so_genai_23_26": [2, 2, 8, 20],
        "delta_capex_pct": [-1, 0, 1, None],
    })
    bo = BoPhanTich()
    so_cap, pearson, spearman = bo._tinh_tuong_quan(bang, "delta_capex_pct")
    assert so_cap == 3
    assert pearson == pytest.approx(0.8660254)
    assert spearman == pytest.approx(0.8660254)


def test_mac_dinh_khong_phu_thuoc_thu_muc_lam_viec(df_mau, tmp_path, monkeypatch):
    # Không có cau_hinh.yaml trong cwd: cấu hình mặc định vẫn đọc từ gốc kho.
    monkeypatch.chdir(tmp_path)
    assert not (tmp_path / "cau_hinh.yaml").exists()
    assert BoPhanTich().moc_chia_giai_doan == (2022, 2023)
    bang = tong_hop(df_mau, ["nhom_nganh"])
    assert not bang.empty
