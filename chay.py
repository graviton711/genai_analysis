"""Diem vao duy nhat cua pipeline sec_genai: chay 4 giai doan va ghi tom tat."""

from __future__ import annotations

import argparse
import json
import logging
import math
import platform
import sys
import time
from pathlib import Path
from typing import Any, Callable

import pandas as pd

GOC = Path(__file__).resolve().parent
LOGGER = logging.getLogger("chay")

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do")
THANH_VIEN = ["25280041", "25280021", "25280097"]
CAU_HOI = (
    "1. Chuyển dịch cơ cấu đầu tư và hiệu quả tài chính (2018–2022 vs 2023–2026): "
    "So với giai đoạn 2018–2022, trong giai đoạn 2023–2026 tỷ trọng chi tiêu vốn "
    "(CapEx / Doanh thu), chi phí nghiên cứu (R&D / Doanh thu) và biên lợi nhuận ròng "
    "(Net Income / Doanh thu) giữa 4 nhóm phân ngành GICS (Bán dẫn & Thiết bị, "
    "Phần mềm & Dịch vụ IT, Nền tảng số & Phần cứng, Y tế & Công nghiệp (Đối chứng) — "
    "mỗi nhóm 11 doanh nghiệp) thay đổi bao nhiêu điểm phần trăm, và doanh nghiệp nào "
    "có mức dịch chuyển lớn nhất? "
    "2. Đối chiếu mức độ đề cập Generative AI với hành động đầu tư thực tế (2023–2026): "
    "Mật độ hồ sơ SEC (10-K, 10-Q, 8-K) đề cập Generative AI "
    "(\"generative AI\" OR \"GenAI\" OR \"large language model\") chênh lệch bao nhiêu lần "
    "giữa 4 nhóm phân ngành GICS, và hệ số tương quan (Pearson, Spearman) giữa số hồ sơ này "
    "với mức thay đổi tỷ trọng CapEx / Doanh thu, R&D / Doanh thu trên 44 doanh nghiệp "
    "là bao nhiêu?"
)


def _them_src_vao_sys_path() -> None:
    """Them thu muc src cua kho vao sys.path de nap goi sec_genai.

    Tra ve:
        Khong co gia tri tra ve.
    """
    duong_dan_src = str(GOC / "src")
    if duong_dan_src not in sys.path:
        sys.path.insert(0, duong_dan_src)


def _doc_tham_so(argv: list[str] | None) -> argparse.Namespace:
    """Doc tham so dong lenh cua chay.py.

    Tham so:
        argv: danh sach tham so; None de argparse doc tu sys.argv.

    Tra ve:
        Namespace gom giai_doan va cau_hinh.

    Ngoai le:
        SystemExit: khi tham so khong hop le (argparse thoat voi ma khac 0).
    """
    bo_doc = argparse.ArgumentParser(description="Chay pipeline sec_genai.")
    bo_doc.add_argument(
        "--giai-doan",
        required=True,
        choices=[*CAC_GIAI_DOAN, "tat-ca"],
        help="Giai doan can chay.",
    )
    bo_doc.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Duong dan tep cau hinh (mac dinh cau_hinh.yaml o goc kho).",
    )
    return bo_doc.parse_args(argv)


def _lay_duong_dan(cau_hinh: Any, khoa: str) -> Path:
    """Lay mot duong dan trong cau hinh, tinh tu thu muc goc kho.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.
        khoa: ten duong dan trong khoa 'duong_dan' cua cau hinh.

    Tra ve:
        Duong dan tuyet doi trong he thong tep.

    Ngoai le:
        LoiCauHinhError: khi khoa 'duong_dan' khong phai bang anh xa hoac thieu khoa con.
    """
    from sec_genai.lop_co_so import LoiCauHinhError

    bang_duong_dan = cau_hinh["duong_dan"]
    if not isinstance(bang_duong_dan, dict):
        raise LoiCauHinhError("Khoa 'duong_dan' trong cau hinh phai la bang anh xa")
    if khoa not in bang_duong_dan:
        raise LoiCauHinhError(f"Thieu duong dan '{khoa}' trong cau hinh")
    duong_dan = Path(str(bang_duong_dan[khoa]))
    return duong_dan if duong_dan.is_absolute() else GOC / duong_dan


def _duong_dan_tuong_doi(duong_dan: Path) -> str:
    """Doi duong dan thanh dang tuong doi tu goc kho khi co the.

    Tham so:
        duong_dan: duong dan can doi.

    Tra ve:
        Chuoi duong dan dung dau '/' khi nam trong goc kho de ghi vao
        tom_tat.json va nhat_ky.log; neu nam ngoai goc kho (vi du thu muc
        tam khi kiem thu) chi tra ten tep, de nhat ky khong chua duong dan
        tuyet doi.
    """
    duong_dan = Path(duong_dan)
    if not duong_dan.is_absolute():
        return duong_dan.as_posix()
    try:
        return duong_dan.resolve().relative_to(GOC).as_posix()
    except ValueError:
        return duong_dan.name


def _thiet_lap_nhat_ky(cau_hinh: Any) -> Path:
    """Cau hinh ghi nhat ky cua lan chay vao tep nhat_ky trong cau hinh.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.

    Tra ve:
        Duong dan tep nhat ky da mo.
    """
    tep_nhat_ky = _lay_duong_dan(cau_hinh, "nhat_ky")
    tep_nhat_ky.parent.mkdir(parents=True, exist_ok=True)
    bo_ghi = logging.FileHandler(tep_nhat_ky, mode="w", encoding="utf-8")
    bo_ghi.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    goc = logging.getLogger()
    for bo_cu in list(goc.handlers):
        goc.removeHandler(bo_cu)
        bo_cu.close()
    goc.setLevel(logging.INFO)
    goc.addHandler(bo_ghi)
    return tep_nhat_ky


def _doc_csv(duong_dan: Path) -> pd.DataFrame:
    """Doc tep CSV trung gian hoac sach, giu cot cik la chuoi 10 ky tu.

    Tham so:
        duong_dan: duong dan tep CSV can doc.

    Tra ve:
        DataFrame doc tu tep.

    Ngoai le:
        LoiDuLieuError: khi tep khong ton tai, rong hoac khong doc duoc.
    """
    from sec_genai.lop_co_so import LoiDuLieuError

    if not duong_dan.is_file():
        raise LoiDuLieuError(f"Khong tim thay tep: {duong_dan}")
    try:
        return pd.read_csv(duong_dan, dtype={"cik": str})
    except pd.errors.EmptyDataError as err:
        raise LoiDuLieuError(f"Tep CSV rong: {duong_dan}") from err
    except (OSError, UnicodeDecodeError, pd.errors.ParserError) as err:
        raise LoiDuLieuError(f"Khong doc duoc tep CSV {duong_dan}: {err}") from err


def _ghi_csv(df: pd.DataFrame, duong_dan: Path) -> None:
    """Ghi DataFrame ra tep CSV ma hoa UTF-8, tao thu muc cha neu can.

    Tham so:
        df: bang du lieu can ghi.
        duong_dan: duong dan tep CSV dich.

    Tra ve:
        Khong co gia tri tra ve.
    """
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(duong_dan, index=False, encoding="utf-8")


def _chuan_hoa_json(gia_tri: Any) -> Any:
    """Doi kieu du lieu pandas/numpy va NaN thanh gia tri JSON hop le.

    Tham so:
        gia_tri: gia tri bat ky can dua vao tom_tat.json.

    Tra ve:
        Gia tri tuong duong chi gom kieu JSON co ban.
    """
    if isinstance(gia_tri, dict):
        return {
            str(khoa): _chuan_hoa_json(gia_tri_con)
            for khoa, gia_tri_con in gia_tri.items()
        }
    if isinstance(gia_tri, (list, tuple)):
        return [_chuan_hoa_json(phan_tu) for phan_tu in gia_tri]
    if isinstance(gia_tri, Path):
        return _duong_dan_tuong_doi(gia_tri)
    if gia_tri is None:
        return None
    if hasattr(gia_tri, "item") and not isinstance(gia_tri, (str, bytes)):
        try:
            gia_tri = gia_tri.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(gia_tri, float) and not math.isfinite(gia_tri):
        return None
    try:
        if pd.isna(gia_tri):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(gia_tri, (str, int, float, bool)):
        return gia_tri
    return str(gia_tri)


def _ghi_tom_tat(cau_hinh: Any, du_lieu: dict[str, Any]) -> Path:
    """Ghi tep tom_tat.json ma hoa UTF-8 tu tu dien du lieu.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.
        du_lieu: tu dien cac khoa cap ngoai cung cua tom_tat.json.

    Tra ve:
        Duong dan tep tom_tat.json da ghi.
    """
    duong_dan = _lay_duong_dan(cau_hinh, "tom_tat")
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    noi_dung = json.dumps(
        _chuan_hoa_json(du_lieu), ensure_ascii=False, indent=2, allow_nan=False
    )
    duong_dan.write_text(noi_dung + "\n", encoding="utf-8")
    return duong_dan


class _NapEftsDaTai:
    """Bo nap EFTS dung lai bang da tai san thay vi doc tep JSON them lan nua.

    BoHopNhatNguon chi can giao dien nap(duong_dan) -> DataFrame, nen lop bao
    noi bo nay dung lai duoc bang EFTS da tai ma khong doi API cong khai cua
    sec_genai.nap.

    Tham so:
        bang: Bang EFTS da tai san voi cac cot cik, nam_nop va so ho so.
        so_dong_bo_qua: So hit EFTS da bi bo qua khi tai bang san,
            de bo hop nhat cong dung tong so dong bi bo qua.

    Tra ve:
        The hien _NapEftsDaTai tra ban sao bang da tai qua `nap`.

    Ngoai le:
        Khong phat sinh khi khoi tao; bang da tai do noi goi dam bao hop le.
    """

    def __init__(self, bang: pd.DataFrame, so_dong_bo_qua: int = 0) -> None:
        """Giu bang EFTS da tai de tra lai cho moi lan nap.

        Tham so:
            bang: Bang EFTS da tai san can giu lai.
            so_dong_bo_qua: Bo dem dong bo qua cua lan tai bang san.

        Tra ve:
            Khong co gia tri tra ve.
        """
        self._bang = bang
        self.so_dong_bo_qua = int(so_dong_bo_qua)

    def nap(self, duong_dan: Path) -> pd.DataFrame:
        """Tra ban sao bang EFTS da tai, bo qua duong dan tep goc.

        Tham so:
            duong_dan: Duong dan tep goc bi bo qua vi bang da co san.

        Tra ve:
            Ban sao cua bang EFTS da tai, khong chia se du lieu goc.
        """
        return self._bang.copy()

    def __repr__(self) -> str:
        """Mo ta ngan rang day la bo nap EFTS da tai san.

        Tra ve:
            Chuoi "NapSecEfts(da_tai)" de ghi nhat ky.
        """
        return "NapSecEfts(da_tai)"


def _chay_nap(
    cau_hinh: Any,
    ho_so: pd.DataFrame | None = None,
    so_dong_bo_qua_efts: int = 0,
) -> dict[str, Any]:
    """Chay giai doan nap: hop nhat 3 nguon tho va ghi bang trung gian.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.
        ho_so: bang EFTS da tai san (cot cik, nam_nop, so_ho_so_genai_nam).
            Khi truyen bang nay, buoc hop nhat dung lai bang do thay vi doc
            lai thu muc EFTS; khi None, ham tu nap EFTS nhu truoc.
        so_dong_bo_qua_efts: so hit bo qua ghi nhan khi tai bang EFTS san.

    Tra ve:
        Tu dien gom so_dong_vao (= so_dong_ra + so_dong_loai), so_dong_ra,
        so_dong_loai va so_dong_loai_chi_tiet (facts, efts, sp500_cik_trung).

    Ngoai le:
        LoiDuLieuError: khi nguon tho thieu hoac sai cau truc, ke ca loi doc
            tep EFTS tu NapSecEfts khi ho_so la None.
        ThieuCotError: khi CSV S&P 500 thieu cot bat buoc.
    """
    from sec_genai.nap import BoHopNhatNguon, NapSecEfts, NapSecFacts, NapSp500Csv

    bat_dau = time.perf_counter()
    LOGGER.info("Bat dau giai doan nap")
    thu_muc_raw = _lay_duong_dan(cau_hinh, "raw")
    bo_nap_facts = NapSecFacts(cau_hinh)
    bo_nap_sp500 = NapSp500Csv()
    if ho_so is None:
        bo_nap_efts: Any = NapSecEfts(cau_hinh)
    else:
        bo_nap_efts = _NapEftsDaTai(ho_so, so_dong_bo_qua_efts)
    bo_hop_nhat = BoHopNhatNguon(
        cau_hinh,
        bo_nap_facts,
        bo_nap_efts,
        bo_nap_sp500,
    )
    df = bo_hop_nhat.hop_nhat(thu_muc_raw)
    duong_dan_ra = _lay_duong_dan(cau_hinh, "interim_hop_nhat")
    _ghi_csv(df, duong_dan_ra)
    thoi_gian = time.perf_counter() - bat_dau
    so_dong_loai = int(bo_hop_nhat.so_dong_bo_qua)
    so_fact = int(bo_nap_facts.so_dong_bo_qua)
    so_eft = int(getattr(bo_nap_efts, "so_dong_bo_qua", 0))
    so_sp500 = int(bo_nap_sp500.so_dong_bo_qua)
    so_dong_loai_chi_tiet = {
        "facts": so_fact,
        "efts": so_eft,
        "sp500_cik_trung": so_dong_loai - so_fact - so_eft - so_sp500,
    }
    so_dong_ra = len(df)
    so_dong_vao = so_dong_ra + so_dong_loai
    LOGGER.info(
        "Xong giai doan nap: tep_ra=%s, so_dong_vao=%d, so_dong_ra=%d, "
        "so_dong_loai=%d, so_dong_loai_chi_tiet=%s, "
        "ly_do='bo qua dong ngoai mien/loai bieu mau, trung adsh va "
        "CIK trung', thoi_gian=%.2fs",
        _duong_dan_tuong_doi(duong_dan_ra), so_dong_vao, so_dong_ra,
        so_dong_loai, so_dong_loai_chi_tiet, thoi_gian,
    )
    return {
        "so_dong_vao": so_dong_vao,
        "so_dong_ra": so_dong_ra,
        "so_dong_loai": so_dong_loai,
        "so_dong_loai_chi_tiet": so_dong_loai_chi_tiet,
    }


def _chay_lam_sach(cau_hinh: Any) -> dict[str, Any]:
    """Chay giai doan lam-sach: lam sach bang trung gian va ghi bang sach.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.

    Tra ve:
        Tu dien gom so_dong_tho, so_dong_sach va thong_ke_lam_sach.

    Ngoai le:
        LoiDuLieuError: khi bang trung gian thieu, rong hoac cot val toan thieu.
        ThieuCotError: khi bang trung gian thieu cot bat buoc.
    """
    from sec_genai.lam_sach import BoLamSach

    bat_dau = time.perf_counter()
    LOGGER.info("Bat dau giai doan lam-sach")
    duong_dan_vao = _lay_duong_dan(cau_hinh, "interim_hop_nhat")
    df_truoc = _doc_csv(duong_dan_vao)
    bo_lam_sach = BoLamSach(cau_hinh)
    df_sau = bo_lam_sach.xu_ly(df_truoc)
    thong_ke = bo_lam_sach.bao_cao_gan_nhat
    duong_dan_ra = _lay_duong_dan(cau_hinh, "processed_sach")
    _ghi_csv(df_sau, duong_dan_ra)
    thoi_gian = time.perf_counter() - bat_dau
    so_dong_loai = len(df_truoc) - len(df_sau)
    LOGGER.info(
        "Xong giai doan lam-sach: tep_vao=%s, tep_ra=%s, so_dong_vao=%d, "
        "so_dong_ra=%d, so_dong_loai=%d, "
        "ly_do='loai dong thieu, sai kieu, trung hoac khong chuan hoa', "
        "thong_ke=%s, thoi_gian=%.2fs",
        _duong_dan_tuong_doi(duong_dan_vao), _duong_dan_tuong_doi(duong_dan_ra),
        len(df_truoc), len(df_sau), so_dong_loai, dict(thong_ke), thoi_gian,
    )
    return {
        "so_dong_tho": len(df_truoc),
        "so_dong_sach": len(df_sau),
        "thong_ke_lam_sach": dict(thong_ke),
    }


def _chay_phan_tich(cau_hinh: Any) -> dict[str, Any]:
    """Chay giai doan phan-tich: tinh chi so, tong hop va ghi 2 bang ket qua.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.

    Tra ve:
        Tu dien gom ket_qua va danh sach duong dan bang.

    Ngoai le:
        LoiDuLieuError: khi bang sach thieu, rong hoac du lieu khong hop le.
        ThieuCotError: khi bang sach thieu cot bat buoc.
    """
    from sec_genai.lop_co_so import LoiCauHinhError
    from sec_genai.phan_tich import BoPhanTich

    bat_dau = time.perf_counter()
    LOGGER.info("Bat dau giai doan phan-tich")
    duong_dan_vao = _lay_duong_dan(cau_hinh, "processed_sach")
    df = _doc_csv(duong_dan_vao)
    bo_phan_tich = BoPhanTich(cau_hinh)
    ket_qua = bo_phan_tich.tra_loi(df)
    bang_theo_nhom = bo_phan_tich.tong_hop_theo(df, ["nhom_nganh", "giai_doan"])
    df_nam = bo_phan_tich.tinh_chi_so_nam(df)
    bang_thay_doi = bo_phan_tich.tinh_thay_doi_doanh_nghiep(df_nam)
    thu_muc_bang = _lay_duong_dan(cau_hinh, "bang")
    ten_bang = cau_hinh["ten_bang"]
    if not isinstance(ten_bang, dict) or "b1" not in ten_bang or "b2" not in ten_bang:
        raise LoiCauHinhError("Khoa 'ten_bang' phai co khoa con b1 va b2")
    duong_dan_b1 = thu_muc_bang / str(ten_bang["b1"])
    duong_dan_b2 = thu_muc_bang / str(ten_bang["b2"])
    _ghi_csv(bang_theo_nhom, duong_dan_b1)
    _ghi_csv(bang_thay_doi, duong_dan_b2)
    thoi_gian = time.perf_counter() - bat_dau
    danh_sach_bang = [
        _duong_dan_tuong_doi(duong_dan_b1),
        _duong_dan_tuong_doi(duong_dan_b2),
    ]
    LOGGER.info(
        "Xong giai doan phan-tich: tep_vao=%s, so_dong_vao=%d, so_dong_ra=%d, "
        "so_dong_loai=0, ly_do='tong hop va tinh chi so, khong loai dong', "
        "bang=%s, thoi_gian=%.2fs",
        _duong_dan_tuong_doi(duong_dan_vao), len(df), len(df), danh_sach_bang, thoi_gian,
    )
    return {"ket_qua": ket_qua, "bang": danh_sach_bang}


def _chay_bieu_do(
    cau_hinh: Any, ho_so: pd.DataFrame | None = None
) -> dict[str, Any]:
    """Chay giai doan bieu-do: ve 4 hinh tu bang sach vao thu muc hinh.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.
        ho_so: bang EFTS da tai san (cot cik, nam_nop, so_ho_so_genai_nam).
            Khi truyen bang nay (duong tat-ca), ham khong doc lai du lieu
            EFTS. Khi None, ham tu nap EFTS tu thu muc trong cau hinh
            (duong_dan.efts, mac dinh data/raw/efts) nen chay doc lap bang
            --giai-doan bieu-do van duoc nhung gio phu thuoc du lieu EFTS do.

    Tra ve:
        Tu dien gom danh sach duong dan hinh da tao.

    Ngoai le:
        LoiDuLieuError: khi bang sach thieu, rong hoac du lieu khong hop le,
            hoac khi tu nap EFTS ma tep EFTS thieu/sai cau truc (NapSecEfts).
        ThieuCotError: khi bang sach hoac bang EFTS thieu cot bat buoc.
    """
    from sec_genai.bieu_do import BoVeBieuDo
    from sec_genai.nap import NapSecEfts

    bat_dau = time.perf_counter()
    LOGGER.info("Bat dau giai doan bieu-do")
    duong_dan_vao = _lay_duong_dan(cau_hinh, "processed_sach")
    df = _doc_csv(duong_dan_vao)
    thu_muc_hinh = _lay_duong_dan(cau_hinh, "hinh")
    thu_muc_hinh.mkdir(parents=True, exist_ok=True)
    if ho_so is None:
        ho_so = NapSecEfts(cau_hinh).nap(_lay_duong_dan(cau_hinh, "efts"))
    bo_bieu_do = BoVeBieuDo(cau_hinh, ho_so)
    danh_sach_hinh = bo_bieu_do.ve_tat_ca(df, thu_muc_hinh)
    hinh = []
    for duong_dan in danh_sach_hinh:
        duong_dan_hinh = Path(duong_dan)
        if not duong_dan_hinh.is_absolute():
            if len(duong_dan_hinh.parts) == 1:
                duong_dan_hinh = thu_muc_hinh / duong_dan_hinh
            else:
                duong_dan_hinh = GOC / duong_dan_hinh
        hinh.append(_duong_dan_tuong_doi(duong_dan_hinh))
    thoi_gian = time.perf_counter() - bat_dau
    LOGGER.info(
        "Xong giai doan bieu-do: tep_vao=%s, so_dong_vao=%d, so_dong_ra=%d, "
        "so_dong_loai=0, ly_do='xuat hinh, khong loai dong', so_hinh=%d, "
        "thoi_gian=%.2fs",
        _duong_dan_tuong_doi(duong_dan_vao), len(df), len(df), len(hinh), thoi_gian,
    )
    return {"hinh": hinh}


def _chay_tat_ca(cau_hinh: Any) -> dict[str, Any]:
    """Chay du 4 giai doan theo thu tu va ghi ket_qua/tom_tat.json.

    Bang EFTS duoc tai mot lan duy nhat o dau lan chay va dung chung cho
    buoc nap (thong qua _NapEftsDaTai) lan buoc bieu-do, tranh doc lai tep
    EFTS hai lan.

    Tham so:
        cau_hinh: doi tuong CauHinh da nap.

    Tra ve:
        Tu dien noi dung da ghi vao tom_tat.json.

    Ngoai le:
        LoiDuAnError: khi mot giai doan that bai.
    """
    from sec_genai.nap import NapSecEfts

    bat_dau = time.perf_counter()
    LOGGER.info("Bat dau chay tat-ca giai doan")
    bo_nap_efts = NapSecEfts(cau_hinh)
    ho_so = bo_nap_efts.nap(_lay_duong_dan(cau_hinh, "efts"))
    _chay_nap(cau_hinh, ho_so, int(bo_nap_efts.so_dong_bo_qua))
    print("[xong] nap")
    ket_qua_lam_sach = _chay_lam_sach(cau_hinh)
    print("[xong] lam-sach")
    ket_qua_phan_tich = _chay_phan_tich(cau_hinh)
    print("[xong] phan-tich")
    ket_qua_bieu_do = _chay_bieu_do(cau_hinh, ho_so)
    print("[xong] bieu-do")

    bang_duong_dan = cau_hinh["duong_dan"]
    nguon_du_lieu = [
        {
            "ten": "SEC EDGAR XBRL Company Facts",
            "loai": "json",
            "duong_dan": str(bang_duong_dan["facts"]),
        },
        {
            "ten": "SEC EDGAR Full-Text Search (EFTS)",
            "loai": "json",
            "duong_dan": str(bang_duong_dan["efts"]),
        },
        {
            "ten": "S&P 500 GICS Constituents",
            "loai": "csv",
            "duong_dan": str(bang_duong_dan["sp500"]),
        },
    ]
    thoi_gian = time.perf_counter() - bat_dau
    tom_tat = {
        "nhom": "29",
        "thanh_vien": list(THANH_VIEN),
        "cau_hoi": CAU_HOI,
        "nguon_du_lieu": nguon_du_lieu,
        "so_dong_tho": ket_qua_lam_sach["so_dong_tho"],
        "so_dong_sach": ket_qua_lam_sach["so_dong_sach"],
        "thong_ke_lam_sach": ket_qua_lam_sach["thong_ke_lam_sach"],
        "ket_qua": ket_qua_phan_tich["ket_qua"],
        "hinh": ket_qua_bieu_do["hinh"],
        "bang": ket_qua_phan_tich["bang"],
        "seed": int(cau_hinh["seed"]),
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(thoi_gian, 2),
    }
    duong_dan_tom_tat = _ghi_tom_tat(cau_hinh, tom_tat)
    LOGGER.info(
        "Xong tat-ca: tom_tat=%s, so_dong_tho=%d, so_dong_sach=%d, "
        "so_bang=%d, so_hinh=%d, thoi_gian=%.2fs",
        _duong_dan_tuong_doi(duong_dan_tom_tat), tom_tat["so_dong_tho"],
        tom_tat["so_dong_sach"], len(tom_tat["bang"]), len(tom_tat["hinh"]), thoi_gian,
    )
    return tom_tat


def _chay_mot_giai_doan(ten_giai_doan: str, cau_hinh: Any) -> None:
    """Chay mot giai doan don le va in dong [xong] tuong ung.

    Tham so:
        ten_giai_doan: ten giai doan trong CAC_GIAI_DOAN.
        cau_hinh: doi tuong CauHinh da nap.

    Tra ve:
        Khong co gia tri tra ve.
    """
    cac_ham: dict[str, Callable[[Any], dict[str, Any]]] = {
        "nap": _chay_nap,
        "lam-sach": _chay_lam_sach,
        "phan-tich": _chay_phan_tich,
        "bieu-do": _chay_bieu_do,
    }
    cac_ham[ten_giai_doan](cau_hinh)
    print(f"[xong] {ten_giai_doan}")


def main(argv: list[str] | None = None) -> int:
    """Diem vao dong lenh cua chay.py.

    Tham so:
        argv: danh sach tham so dong lenh; None de argparse doc sys.argv.

    Tra ve:
        Ma thoat 0 neu chay thanh cong, khac 0 neu co loi.
    """
    _them_src_vao_sys_path()
    try:
        from sec_genai.cau_hinh import CauHinh
        from sec_genai.lop_co_so import LoiDuAnError

        tham_so = _doc_tham_so(argv)
        duong_dan_cau_hinh = Path(tham_so.cau_hinh)
        if not duong_dan_cau_hinh.is_absolute():
            duong_dan_cau_hinh = GOC / duong_dan_cau_hinh
        cau_hinh = CauHinh.tu_yaml(duong_dan_cau_hinh)
    except ImportError as loi:
        print(f"[loi] {type(loi).__name__}: {loi}", file=sys.stderr)
        return 1
    except LoiDuAnError as loi:
        print(f"[loi] {loi}", file=sys.stderr)
        return 1

    try:
        _thiet_lap_nhat_ky(cau_hinh)
        LOGGER.info(
            "Cau hinh: %r, tep=%s", cau_hinh, _duong_dan_tuong_doi(duong_dan_cau_hinh)
        )
        if tham_so.giai_doan == "tat-ca":
            _chay_tat_ca(cau_hinh)
        else:
            _chay_mot_giai_doan(tham_so.giai_doan, cau_hinh)
    except LoiDuAnError as loi:
        LOGGER.error("Loi du an: %s", loi)
        print(f"[loi] {loi}", file=sys.stderr)
        return 1
    except Exception as loi:  # noqa: BLE001 - khong de traceback tran ra man hinh
        LOGGER.exception("Loi khong luong truoc")
        print(f"[loi] {type(loi).__name__}: {loi}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
