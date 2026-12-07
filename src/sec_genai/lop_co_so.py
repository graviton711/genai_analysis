class LoiDuAnError(Exception):
    """Ngoại lệ gốc của toàn dự án."""


class LoiCauHinhError(LoiDuAnError):
    """Lỗi khi thiếu tệp hoặc thiếu khóa trong cau_hinh.yaml."""


class ThieuCotError(LoiDuAnError):
    """Lỗi khi DataFrame thiếu cột bắt buộc."""


class LoiDuLieuError(LoiDuAnError):
    """Lỗi khi bảng rỗng, tệp không tồn tại, hoặc cột toàn NaN."""