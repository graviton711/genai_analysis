"""Nap va hop nhat du lieu tu SEC EDGAR (facts, EFTS) va bang S&P 500 GICS."""

import json
import logging
from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BoNapDuLieu, LoiDuLieuError

LOGGER = logging.getLogger(__name__)


def _tep_tuong_doi_de_log(duong_dan: Path) -> str:
    """Đổi đường dẫn thành dạng tương đối từ gốc kho để ghi nhật ký.

    Tham số:
        duong_dan: Đường dẫn tệp/thư mục cần ghi log.

    Trả về:
        Đường dẫn tương đối dùng dấu '/' khi nằm trong gốc kho; nếu nằm
        ngoài gốc kho (ví dụ thư mục tạm khi kiểm thử) chỉ trả tên tệp,
        để nhật ký không chứa đường dẫn tuyệt đối.
    """
    duong_dan = Path(duong_dan)
    if not duong_dan.is_absolute():
        return duong_dan.as_posix()
    goc = Path(__file__).resolve().parents[2]
    try:
        return duong_dan.resolve().relative_to(goc).as_posix()
    except ValueError:
        return duong_dan.name


def _cau_hinh_mac_dinh() -> CauHinh:
    """Doc cau_hinh.yaml o thu muc goc kho dua tren vi tri tep hien tai.

    Tra ve:
        Doi tuong CauHinh cua ca pipeline.

    Ngoai le:
        LoiCauHinhError: khi khong tim thay hoac khong doc duoc cau_hinh.yaml.
    """
    return CauHinh.tu_yaml(Path(__file__).resolve().parents[2] / "cau_hinh.yaml")


class NapSecFacts(BoNapDuLieu):
    """Doc va lam phang cac tep JSON companyfacts (nhanh us-gaap) cua SEC EDGAR.

    Tham so:
        cau_hinh: Cau hinh chua cac moc nam hop le; mac dinh doc
            cau_hinh.yaml o goc kho.

    Tra ve:
        The hien NapSecFacts dung duoc bang `nap` va `chuan_hoa_cik`.

    Ngoai le:
        LoiCauHinhError: khi cau hinh mac dinh thieu khoa bat buoc.
    """

    COT_RA = [
        "cik", "symbol_tep", "tag", "unit", "form", "fy", "fp",
        "start", "end", "filed", "val",
    ]

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Khoi tao bo nap SEC companyfacts.

        Tham so:
            cau_hinh: doi tuong CauHinh; mac dinh doc cau_hinh.yaml o goc kho.

        Tra ve:
            Khong co gia tri tra ve.
        """
        self._cau_hinh = cau_hinh if cau_hinh is not None else _cau_hinh_mac_dinh()

    @staticmethod
    def chuan_hoa_cik(cik: int | str) -> str:
        """Chuan hoa ma CIK ve chuoi dung 10 chu so dem so 0 o dau.

        Tham so:
            cik: ma CIK dang so nguyen hoac chuoi.

        Tra ve:
            Chuoi CIK gom dung 10 chu so.

        Ngoai le:
            LoiDuLieuError: khi CIK khong chuyen doi duoc sang so nguyen khong am.
        """
        if cik is None or pd.isna(cik):
            raise LoiDuLieuError(f"Ma CIK khong hop le: {cik!r}")
        try:
            so = int(str(cik).strip())
        except ValueError as err:
            raise LoiDuLieuError(f"Ma CIK khong hop le: {cik!r}") from err
        if so < 0:
            raise LoiDuLieuError(f"Ma CIK khong hop le: {cik!r}")
        return str(so).zfill(10)

    def nap(self, duong_dan: Path) -> pd.DataFrame:
        """Doc mot tep hoac ca thu muc JSON companyfacts thanh bang phang.

        Tham so:
            duong_dan: tep .json hoac thu muc chua cac tep CIK*_*.json.

        Tra ve:
            DataFrame voi cac cot: cik, symbol_tep, tag, unit, form, fy, fp,
            start, end, filed, val.

        Ngoai le:
            LoiDuLieuError: khi duong dan khong ton tai, khong co tep JSON,
                JSON loi hoac khong dung cau truc companyfacts.
        """
        duong_dan = Path(duong_dan)
        self.kiem_tra_duong_dan(duong_dan)
        cac_tep = sorted(duong_dan.glob("*.json")) if duong_dan.is_dir() else [duong_dan]
        if not cac_tep:
            raise LoiDuLieuError(f"Khong tim thay tep JSON facts trong: {duong_dan}")

        nam_hop_le_tu = int(self._cau_hinh["nam_hop_le_tu"])
        moc_end = f"{nam_hop_le_tu}-01-01"
        dong: list[tuple] = []
        for tep in cac_tep:
            try:
                du_lieu = json.loads(tep.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as err:
                raise LoiDuLieuError(f"Loi doc JSON tai tep {tep}: {err}") from err
            if (
                not isinstance(du_lieu, dict)
                or "cik" not in du_lieu
                or not isinstance(du_lieu.get("facts"), dict)
            ):
                raise LoiDuLieuError(f"Tep {tep} khong dung cau truc SEC companyfacts")
            cik = self.chuan_hoa_cik(du_lieu["cik"])
            sym_tep = tep.stem.split("_")[-1] if "_" in tep.stem else ""
            gaap = du_lieu["facts"].get("us-gaap", {})
            for tag, tag_obj in gaap.items():
                for unit, ds_quan_sat in tag_obj.get("units", {}).items():
                    for quan_sat in ds_quan_sat:
                        end = quan_sat.get("end")
                        if end and str(end) >= moc_end:
                            dong.append((
                                cik,
                                sym_tep,
                                tag,
                                unit,
                                quan_sat.get("form"),
                                quan_sat.get("fy"),
                                quan_sat.get("fp"),
                                quan_sat.get("start"),
                                end,
                                quan_sat.get("filed"),
                                quan_sat.get("val"),
                            ))
        LOGGER.info(
            "Nap facts: %d tep, %d quan sat tu nam %d",
            len(cac_tep), len(dong), nam_hop_le_tu,
        )
        return pd.DataFrame(dong, columns=self.COT_RA)


class NapSecEfts(BoNapDuLieu):
    """Doc bo dem JSON ket qua SEC EFTS va dem ho so nhac GenAI theo (cik, nam).

    Tham so:
        cau_hinh: Cau hinh chua danh sach loai ho so hop le; mac dinh doc
            cau_hinh.yaml o goc kho.

    Tra ve:
        The hien NapSecEfts dung duoc bang `nap` de dem ho so theo nam nop.

    Ngoai le:
        LoiCauHinhError: khi cau hinh mac dinh thieu khoa bat buoc.
    """

    COT_RA = ["cik", "nam_nop", "so_ho_so_genai_nam"]

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Khoi tao bo nap SEC EFTS.

        Tham so:
            cau_hinh: doi tuong CauHinh; mac dinh doc cau_hinh.yaml o goc kho.

        Tra ve:
            Khong co gia tri tra ve.
        """
        cau_hinh = cau_hinh if cau_hinh is not None else _cau_hinh_mac_dinh()
        self._loai_ho_so = {str(loai) for loai in cau_hinh["loai_hoso_genai"]}

    def nap(self, duong_dan: Path) -> pd.DataFrame:
        """Doc tep hoac thu muc JSON EFTS va dem ho so the loai hop le theo (cik, nam).

        Tham so:
            duong_dan: tep .json hoac thu muc chua cac tep CIK*_*.json cua EFTS.

        Tra ve:
            DataFrame gom cac cot: cik, nam_nop, so_ho_so_genai_nam.

        Ngoai le:
            LoiDuLieuError: khi duong dan khong ton tai, khong co tep JSON,
                JSON loi hoac khong dung cau truc EFTS.
        """
        duong_dan = Path(duong_dan)
        self.kiem_tra_duong_dan(duong_dan)
        cac_tep = sorted(duong_dan.glob("*.json")) if duong_dan.is_dir() else [duong_dan]
        if not cac_tep:
            raise LoiDuLieuError(f"Khong tim thay tep JSON EFTS trong: {duong_dan}")

        ban_ghi: list[tuple[str, int, str]] = []
        for tep in cac_tep:
            try:
                du_lieu = json.loads(tep.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as err:
                raise LoiDuLieuError(f"Loi doc JSON EFTS tai tep {tep}: {err}") from err
            hits = du_lieu.get("hits", {}).get("hits") if isinstance(du_lieu, dict) else None
            if hits is None:
                raise LoiDuLieuError(f"Tep {tep} khong dung cau truc SEC EFTS")
            cik_tep = ""
            if tep.stem.startswith("CIK"):
                cik_tep = tep.stem.split("_")[0].removeprefix("CIK")
            for chi_so, hit in enumerate(hits):
                src = hit.get("_source", {}) if isinstance(hit, dict) else {}
                form = src.get("form")
                if form and form not in self._loai_ho_so:
                    continue
                ciks = src.get("ciks") or ([cik_tep] if cik_tep else [])
                file_date = str(src.get("file_date", ""))
                if not ciks or len(file_date) < 4 or not file_date[:4].isdigit():
                    continue
                cik = NapSecFacts.chuan_hoa_cik(ciks[0])
                adsh = str(src.get("adsh") or f"{tep.stem}-{chi_so}")
                ban_ghi.append((cik, int(file_date[:4]), adsh))

        if not ban_ghi:
            return pd.DataFrame(columns=self.COT_RA)
        df = pd.DataFrame(ban_ghi, columns=["cik", "nam_nop", "adsh"]).drop_duplicates()
        ket_qua = (
            df.groupby(["cik", "nam_nop"], as_index=False)["adsh"]
            .count()
            .rename(columns={"adsh": "so_ho_so_genai_nam"})
        )
        LOGGER.info(
            "Nap EFTS: %d tep, %d ho so hop le sau khu trung adsh",
            len(cac_tep), len(df),
        )
        return ket_qua


class NapSp500Csv(BoNapDuLieu):
    """Doc bang danh muc phan nganh GICS cua S&P 500 tu tep CSV.

    Tham so:
        Khong co tham so khoi tao rieng; cac cot bat buoc la thuoc tinh lop.

    Tra ve:
        The hien NapSp500Csv dung duoc bang `nap` de doc tep danh muc CSV.

    Ngoai le:
        Khong phat sinh khi khoi tao; loi doc tep do `nap` phat sinh.
    """

    COT_GOC = ["Symbol", "Security", "GICS Sector", "GICS Sub-Industry", "CIK"]
    COT_RA = ["cik", "symbol", "ten_cong_ty", "gics_sector", "gics_sub_industry"]

    def nap(self, duong_dan: Path) -> pd.DataFrame:
        """Doc tep CSV S&P 500, kiem tra cot va chuan hoa khoa CIK.

        Tham so:
            duong_dan: duong dan toi sp500_constituents.csv.

        Tra ve:
            DataFrame gom cac cot: cik, symbol, ten_cong_ty, gics_sector,
            gics_sub_industry.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai, khong doc duoc hoac rong.
            ThieuCotError: khi tep CSV thieu cot bat buoc.
        """
        duong_dan = Path(duong_dan)
        self.kiem_tra_duong_dan(duong_dan)
        try:
            df = pd.read_csv(duong_dan)
        except pd.errors.EmptyDataError as err:
            raise LoiDuLieuError(f"Tep CSV rong: {duong_dan}") from err
        except (OSError, pd.errors.ParserError) as err:
            raise LoiDuLieuError(f"Khong doc duoc tep CSV {duong_dan}: {err}") from err
        if df.empty:
            raise LoiDuLieuError(f"Tep CSV rong: {duong_dan}")
        self.kiem_tra_cot(df, self.COT_GOC, str(duong_dan))

        ket_qua = pd.DataFrame({
            "cik": df["CIK"].apply(NapSecFacts.chuan_hoa_cik),
            "symbol": df["Symbol"].astype(str).str.strip(),
            "ten_cong_ty": df["Security"].astype(str).str.strip(),
            "gics_sector": df["GICS Sector"].astype(str).str.strip(),
            "gics_sub_industry": df["GICS Sub-Industry"].astype(str).str.strip(),
        })
        LOGGER.info(
            "Nap S&P 500: %d dong tu %s",
            len(ket_qua), _tep_tuong_doi_de_log(duong_dan),
        )
        return ket_qua[self.COT_RA]


class BoHopNhatNguon:
    """Quan he chua: nap va hop nhat 3 nguon facts, EFTS va S&P 500 GICS.

    Tham so:
        cau_hinh: Cau hinh dung chung chua duong dan tep va danh sach cot.
        nap_facts: Bo nap du lieu SEC companyfacts.
        nap_efts: Bo nap du lieu SEC EFTS.
        nap_sp500: Bo nap du lieu S&P 500 CSV.

    Tra ve:
        The hien BoHopNhatNguon dung duoc bang `hop_nhat` de ghep ba nguon.

    Ngoai le:
        Khong phat sinh khi khoi tao; loi nguon do `hop_nhat` phat sinh.
    """

    def __init__(
        self,
        cau_hinh: CauHinh,
        nap_facts: BoNapDuLieu,
        nap_efts: BoNapDuLieu,
        nap_sp500: BoNapDuLieu,
    ) -> None:
        """Khoi tao bo hop nhat nguon.

        Tham so:
            cau_hinh: doi tuong CauHinh chua tham so va danh sach cot.
            nap_facts: bo nap du lieu SEC companyfacts.
            nap_efts: bo nap du lieu SEC EFTS.
            nap_sp500: bo nap du lieu S&P 500 CSV.

        Tra ve:
            Khong co gia tri tra ve.
        """
        self._cau_hinh = cau_hinh
        self._nap_facts = nap_facts
        self._nap_efts = nap_efts
        self._nap_sp500 = nap_sp500

    def hop_nhat(self, thu_muc_tho: Path) -> pd.DataFrame:
        """Nap 3 nguon tu thu muc tho, gan nhom nganh va ghep so ho so GenAI.

        Tham so:
            thu_muc_tho: thu muc goc chua cac tep nguon tho.

        Tra ve:
            DataFrame day du cac cot trong `cot_hop_nhat` cua cau hinh.

        Ngoai le:
            LoiDuLieuError: khi thieu nguon hoac cau hinh sai cau truc.
            ThieuCotError: khi CSV nguon thieu cot bat buoc.
        """
        thu_muc_tho = Path(thu_muc_tho)
        duong_dan = self._cau_hinh["duong_dan"]
        if not isinstance(duong_dan, dict):
            raise LoiDuLieuError("Khoa 'duong_dan' trong cau hinh phai la bang anh xa")
        ten_facts = Path(str(duong_dan["facts"])).name
        ten_efts = Path(str(duong_dan["efts"])).name
        ten_sp500 = Path(str(duong_dan["sp500"])).name

        df_facts = self._nap_facts.nap(thu_muc_tho / ten_facts)
        df_efts = self._nap_efts.nap(thu_muc_tho / ten_efts)
        df_sp500 = self._nap_sp500.nap(thu_muc_tho / ten_sp500)

        so_cik_trung = int(df_sp500["cik"].duplicated().sum())
        df_sp500 = df_sp500.drop_duplicates(subset=["cik"], keep="first")
        LOGGER.info(
            "Nap nguon: facts=%d dong, efts=%d nhom (cik, nam), sp500=%d dong; "
            "khu %d CIK trung",
            len(df_facts), len(df_efts), len(df_sp500), so_cik_trung,
        )

        df_ghep = df_facts.merge(df_sp500, on="cik", how="left")
        khong_khop = int(df_ghep["gics_sub_industry"].isna().sum())
        if khong_khop:
            LOGGER.warning("%d dong facts khong khop CIK trong S&P 500", khong_khop)
        df_ghep["symbol"] = df_ghep["symbol"].fillna(df_ghep["symbol_tep"])

        anh_xa = self._cau_hinh["anh_xa_nhom_nganh"]
        if not isinstance(anh_xa, dict):
            raise LoiDuLieuError("Khoa 'anh_xa_nhom_nganh' trong cau hinh phai la bang anh xa")
        bang_nhom = {sub: nhom for nhom, ds_nganh in anh_xa.items() for sub in ds_nganh}
        df_ghep["nhom_nganh"] = df_ghep["gics_sub_industry"].map(bang_nhom)
        khong_phan_nhom = int(df_ghep["nhom_nganh"].isna().sum())
        if khong_phan_nhom:
            LOGGER.warning(
                "%d dong co gics_sub_industry khong nam trong anh_xa_nhom_nganh",
                khong_phan_nhom,
            )

        start_dt = pd.to_datetime(df_ghep["start"], errors="coerce")
        end_dt = pd.to_datetime(df_ghep["end"], errors="coerce")
        giua_ky = start_dt + (end_dt - start_dt) / 2
        nam_ghep = giua_ky.dt.year.fillna(end_dt.dt.year)
        df_ghep["_nam_ghep"] = nam_ghep.astype("Int64")

        efts_ghep = df_efts.rename(columns={"nam_nop": "_nam_ghep"}).copy()
        efts_ghep["_nam_ghep"] = efts_ghep["_nam_ghep"].astype("Int64")
        df_ghep = df_ghep.merge(efts_ghep, on=["cik", "_nam_ghep"], how="left")
        df_ghep["so_ho_so_genai_nam"] = df_ghep["so_ho_so_genai_nam"].fillna(0).astype(int)

        moc_chia = self._cau_hinh["moc_chia_giai_doan"]
        if not isinstance(moc_chia, list) or len(moc_chia) < 2:
            raise LoiDuLieuError("Khoa 'moc_chia_giai_doan' phai co it nhat 2 moc nam")
        nam_bat_dau_gd2 = int(moc_chia[1])
        nam_ket_thuc = int(self._cau_hinh["nam_ket_thuc"])
        efts_tong = (
            df_efts[df_efts["nam_nop"].between(nam_bat_dau_gd2, nam_ket_thuc)]
            .groupby("cik", as_index=False)["so_ho_so_genai_nam"]
            .sum()
            .rename(columns={"so_ho_so_genai_nam": "tong_ho_so_genai_23_26"})
        )
        df_ghep = df_ghep.merge(efts_tong, on="cik", how="left")
        df_ghep["tong_ho_so_genai_23_26"] = (
            df_ghep["tong_ho_so_genai_23_26"].fillna(0).astype(int)
        )

        cot_ra = self._cau_hinh["cot_hop_nhat"]
        if not isinstance(cot_ra, list):
            raise LoiDuLieuError("Khoa 'cot_hop_nhat' trong cau hinh phai la danh sach cot")
        thieu_cot = [cot for cot in cot_ra if cot not in df_ghep.columns]
        if thieu_cot:
            raise LoiDuLieuError(f"Bang hop nhat thieu cot: {', '.join(thieu_cot)}")
        LOGGER.info("Hop nhat xong: %d dong, %d cot", len(df_ghep), len(cot_ra))
        return df_ghep[cot_ra].reset_index(drop=True)

    def __repr__(self) -> str:
        """Tra mo ta ngan cua bo hop nhat nguon.

        Tra ve:
            Chuoi dang "BoHopNhatNguon(NapSecFacts(), ...)".
        """
        return (
            f"BoHopNhatNguon({self._nap_facts!r}, "
            f"{self._nap_efts!r}, {self._nap_sp500!r})"
        )


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap du lieu tho tu thu muc tong hop hoac mot tep nguon rieng le.

    Tham so:
        duong_dan: thu muc chua facts/, efts/, sp500_constituents.csv,
            hoac mot tep .csv/.json rieng le.

    Tra ve:
        DataFrame doc duoc tu nguon; khong ghi tep nao.

    Ngoai le:
        LoiDuLieuError: khi duong dan khong ton tai hoac dinh dang khong ho tro.
        ThieuCotError: khi tep CSV thieu cot bat buoc.
    """
    duong_dan = Path(duong_dan)
    cau_hinh = _cau_hinh_mac_dinh()
    if duong_dan.is_dir():
        bo_hop = BoHopNhatNguon(
            cau_hinh=cau_hinh,
            nap_facts=NapSecFacts(cau_hinh),
            nap_efts=NapSecEfts(cau_hinh),
            nap_sp500=NapSp500Csv(),
        )
        return bo_hop.hop_nhat(duong_dan)
    if not duong_dan.exists():
        raise LoiDuLieuError(f"Khong tim thay duong dan: {duong_dan}")
    if duong_dan.suffix.lower() == ".csv":
        return NapSp500Csv().nap(duong_dan)
    if duong_dan.suffix.lower() == ".json":
        try:
            noi_dung = json.loads(duong_dan.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as err:
            raise LoiDuLieuError(f"Khong doc duoc tep JSON {duong_dan}: {err}") from err
        if isinstance(noi_dung, dict) and "facts" in noi_dung:
            return NapSecFacts(cau_hinh).nap(duong_dan)
        return NapSecEfts(cau_hinh).nap(duong_dan)
    raise LoiDuLieuError(f"Khong ho tro dinh dang duong dan: {duong_dan}")
