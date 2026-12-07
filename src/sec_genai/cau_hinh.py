from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from sec_genai.lop_co_so import LoiCauHinhError


class CauHinh:
    def __init__(self, du_lieu: dict[str, Any]) -> None:
        self._du_lieu = du_lieu

    @classmethod
    def tu_yaml(cls, duong_dan: str | Path) -> "CauHinh":
        duong_dan = Path(duong_dan)
        if not duong_dan.exists():
            raise LoiCauHinhError(f"Không tìm thấy tệp cấu hình: {duong_dan}")
        with duong_dan.open("r", encoding="utf-8") as f:
            du_lieu = yaml.safe_load(f) or {}
        return cls(du_lieu)

    @property
    def anh_xa_tag(self) -> dict[str, list[str]]:
        return dict(self["anh_xa_tag"])

    @property
    def seed(self) -> int:
        return int(self["seed"])

    def __getitem__(self, khoa: str) -> Any:
        if khoa not in self._du_lieu:
            raise LoiCauHinhError(f"Thiếu khóa cấu hình: {khoa}")
        return self._du_lieu[khoa]

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CauHinh) and self._du_lieu == other._du_lieu

    def __repr__(self) -> str:
        return (
            f"CauHinh(seed={self.seed}, "
            f"nam={self['nam_bat_dau']}..{self['nam_ket_thuc']})"
        )