import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieuError, ThieuCotError


class BoPhanTich:
    """Tính toán và tổng hợp các chỉ số tài chính"""

    def __init__(self, cau_hinh: CauHinh) -> None:
        self._cau_hinh = cau_hinh

    @property
    def moc_chia_giai_doan(self) -> tuple[int, int]:
        pass

    def __repr__(self) -> str:
        pass