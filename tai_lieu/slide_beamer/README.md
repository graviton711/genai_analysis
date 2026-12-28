# Trình chiếu đồ án MTH10605, lớp 25KDL, nhóm 29

Tệp nộp là `../SLIDE.pdf`. Mở `main.tex` để sửa nội dung. Các biểu đồ PDF nằm trong thư mục `figures` nên có thể biên dịch trực tiếp mà không cần chạy Python.

## Biên dịch từ thư mục gốc của dự án

Máy cần Segoe UI Regular và Bold. Trên Windows, dùng Tectonic với đường dẫn đến phông đã cài trên máy.

```powershell
tectonic -X compile tai_lieu/slide_beamer/main.tex -Z search-path=C:/Windows/Fonts
Copy-Item tai_lieu/slide_beamer/main.pdf tai_lieu/SLIDE.pdf
```

Nếu dùng XeLaTeX trên máy đã cài Segoe UI, chạy `xelatex main.tex` hai lần trong thư mục này để đặt đúng vị trí các thành phần.

## Khi thay đổi dữ liệu

Sau khi chạy chương trình chính, dùng `python tai_lieu/slide_beamer/bieu_do.py` để cập nhật ba hình từ kết quả JSON và CSV. Đối chiếu các số trong lời dẫn, bảng và kết luận với báo cáo trước khi biên dịch lại.

## Trình bày trong 10 phút

Sơn mở đầu và giới thiệu câu hỏi (trang 1–2). Khoa trình bày dữ liệu và làm sạch (3–4). Sơn giải thích thiết kế lớp (5–6). Đạt trình bày ba biểu đồ (7–9) và trả lời câu hỏi trên trang 10. Khoa tiếp lời về giới hạn dữ liệu và kết thúc. Dành khoảng 2 phút cho mỗi phần đầu, 3 phút cho biểu đồ và 1 phút cho trang cuối.

Logo và kiểu chữ theo [hệ thống nhận diện HCMUS](https://hcmus.edu.vn/he-thong-nhan-dien-thuong-hieu/). Logo lấy từ thư mục nguồn báo cáo của nhóm.
