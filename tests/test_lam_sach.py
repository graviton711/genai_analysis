from pathlib import Path

import pandas as pd
import pytest

THU_MUC_GOC = Path(__file__).resolve().parent.parent
DUONG_DAN_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"
DUONG_DAN_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "mau_hop_nhat_tho.csv"

        