# Mã nguồn báo cáo LaTeX — Nhóm 29

Báo cáo đồ án "Doanh nghiệp có nhiều hồ sơ về GenAI có tăng đầu tư nhiều hơn?" (MTH10605, HCMUS).

## Biên dịch

Yêu cầu **XeLaTeX** vì báo cáo dùng `fontspec`, `polyglossia` (tiếng Việt) và font TeX Gyre Termes dạng OTF có sẵn trong TeX Live/Tectonic.

- Overleaf: upload thư mục này (hoặc tệp `.zip` của nó) qua **New project → Existing project (.zip)**; đặt **Menu → Compiler → XeLaTeX**, Main document `main.tex`.
- Cục bộ: `tectonic -X compile main.tex --keep-logs` hoặc `xelatex main.tex` chạy hai lần để cập nhật mục lục.

Kết quả là `main.pdf` (14 trang: bìa, mục lục La Mã `i`, thân bài và tài liệu tham khảo đánh số 1–11, Phụ lục A trọn 1 trang mới đánh số 12), được chép sang `../BAO_CAO.pdf` để nộp.

## Cấu trúc

- `main.tex`: cấu hình, trang bìa, mục lục và `\input` các phần.
- `baocao.sty`: khổ A4, lề trái 3 cm, còn lại 2 cm, 12 pt TeX Gyre Termes, giãn dòng 1,3, màu xanh HCMUS, header/footer, hyperref (kèm `xurl` để ngắt URL).
- `sections/`: nội dung 9 mục, tài liệu tham khảo và `phu-luc-a.tex` (Phụ lục A: danh sách 44 doanh nghiệp theo nhóm phân tích kèm phân ngành GICS, sinh từ bảng sạch).
- `logo/hcmus_ngang_vn.png`: logo khóa ngang tiếng Việt chính thức của HCMUS (rộng 7,2 cm trên bìa).
- `figures/h1..h4.png`: bốn biểu đồ kết quả 150 dpi (chép từ `ket_qua/hinh/`).

Font TeX Gyre Termes được tìm theo tên tệp OTF trong bundle TeX Live/Tectonic; nếu bản cài địa phương thiếu font này, cài gói `tex-gyre` (hoặc `fonts-texgyre`) rồi biên dịch lại.
