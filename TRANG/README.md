# TRANG – trang khách T1 (chạy trong Wi-Fi studio)

Python 3.8+ và **Pillow**. Không phụ thuộc macOS: chạy được trên Mac, Windows, VPS Linux.
Tìm ảnh bằng khuôn mặt (`mat.py`) cần thêm `pip install opencv-python-headless numpy` + mô hình trong `mo-hinh/` (chép từ he-thong);
thiếu thì nút quét mặt tự ẩn, "Tìm bằng ảnh" vẫn chạy (so ảnh giống, không cần OpenCV).
Trang web studio (`E:\WEB\website`, duong_dan.json `trang_studio`) chạy ở địa chỉ gốc `/`; trang khách là một dịch vụ của nó.

## Chạy
```
python3 -m pip install pillow              # lần đầu (nên dùng venv riêng, KHÔNG dùng venv của Loop)
python3 may_chu.py                         # cổng 8100, nghe mọi máy trong Wi-Fi
python3 may_chu.py --nghe 127.0.0.1        # chỉ máy này (thử)
python3 may_chu.py --doi-mat-khau          # quên mật khẩu trang quản lý: tạo mới, in ra màn hình
python3 thu.py                             # thử tự động đầu cuối (dữ liệu tạm, ảnh tổng hợp)
```
Lần chạy đầu in **mật khẩu trang quản lý** ra màn hình (chỉ một lần; đổi trong "Cài đặt chung").
Windows: `& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" may_chu.py`.

## Ba trang
| Ai | Địa chỉ | Vào bằng |
|---|---|---|
| Chủ studio | `/quan-ly` | mật khẩu |
| Mọi người (cô dâu chú rể + khách mời) | `/k/<mã>` (mã QR) | không cần, mỗi máy tự có phiên riêng |
| Cô dâu chú rể | `/c/<mã>` | cùng trang trên + quyền chọn ảnh album. Mặc định KHÔNG cần PIN; bật "Bảo vệ bằng PIN" trong cài đặt dự án thì mới hỏi PIN |

Gộp trang 04/12/2026: dự án mới cho khách mời xem tất cả ảnh, yêu cầu sửa của khách mời gửi thẳng studio
(bật "chờ cô dâu chú rể đồng ý" trong cài đặt dự án nếu muốn cách cũ).

## Đặt in ảnh + thanh toán QR (`thanh_toan.py`)
- Trang khách: mở ảnh lớn -> "In ảnh" (hoặc trong khung "Yêu cầu sửa" tick "Đặt in ảnh này"): cỡ, số lượng, họ tên, SĐT,
  nhận tại tiệc / tại studio / giao tận nơi (+ địa chỉ), ghi chú. Gửi sửa + in cùng lúc thì đơn in ghi "in sau khi sửa xong".
- Mục "Đơn in" -> "Thanh toán bằng mã QR": gom mọi đơn chưa trả thành MỘT mã VietQR (ngân hàng + số tài khoản studio
  + số tiền + nội dung `LPxxxxxx IN ANH`). App ngân hàng nào cũng quét được, tiền vào thẳng tài khoản, không phí cổng.
- Xác nhận tiền vào (máy chủ không tự đọc được tài khoản ngân hàng):
  * Giả lập (mặc định, để demo): khách / studio bấm "giả lập ngân hàng báo có" -> trang khách hiện "Đã nhận X đ".
  * Thật: studio xem app ngân hàng rồi bấm "Đã nhận tiền" ở tab "Đơn in & thanh toán".
  * Tự động sau này: dịch vụ báo biến động số dư gọi `POST /api/ngan-hang/bao-co` (khoá tạo trong Cài đặt chung).
- Cài đặt chung > "Thanh toán & in ảnh": ngân hàng, số tài khoản, chủ tài khoản, chế độ, phí giao, bảng giá in.
  Studio tải danh sách in `.csv` (mở bằng Excel) ở tab "Đơn in & thanh toán".

## Tệp
- `may_chu.py` – máy chủ HTTP (thư viện chuẩn), mọi đường dẫn kiểm quyền; ảnh chỉ trả khi người đó được xem.
- `kho.py` – dữ liệu SQLite + luật: trạng thái yêu cầu (`CHUYEN`), lượt sửa, kiểm lời khách gõ, danh sách nút (`NUT`).
- `anh.py` – nhập thư mục ảnh giao (CHỈ ĐỌC), bảng mã ảnh theo băm nội dung, ảnh xem 2048 px + ảnh nhỏ 480 px, nhận bản sửa.
- `web/khach.html` – trang khách + cô dâu chú rể (phong cách haydaymedia.vn + hacchic.group, xem SO/THIET_KE.md).
- `web/quan-ly.html` – trang chủ studio. `web/qr.js` – chép nguyên từ `../../he-thong/qr.js`.
- `mat.py` – tìm theo khuôn mặt (YuNet + SFace, cách làm của he-thong/tim_mat.py), chỉ mục `DU_LIEU/da<số>/mat.npz`.
- `thu.py` – 107 mục thử (gồm API máy sửa). `thu_mat.py "thư mục ảnh mẫu"` – 15 mục thử tìm mặt / ảnh giống với ảnh thật.

## Tìm ảnh (trang khách)
- **Quét khuôn mặt**: camera trực tiếp, tự chụp khi mặt đủ to và ở giữa. Camera trực tiếp chỉ có trên HTTPS / localhost;
  trong Wi-Fi (http) trang tự mở máy ảnh chụp 1 tấm. Hỏi đồng ý lần đầu. Ảnh không lưu.
- **Tìm bằng ảnh**: có mặt người -> tìm theo mặt (nhiều người thì chạm chọn mặt, hoặc chọn "Tìm ảnh giống tấm này");
  không -> ảnh giống: cùng một tấm (dấu vân > 0,9) + ảnh chụp trong ±2 phút quanh tấm đó.
- **Ảnh giống** (trong khung xem): các tấm cùng khoảnh khắc (giờ chụp ±2 phút) + tấm giống rõ.
- Khách mời "chỉ xem ảnh có mặt mình": quét mặt mới mở thêm ảnh; tìm ảnh giống chỉ trong phần đã được xem.

## Dữ liệu
Tất cả nằm trong `../DU_LIEU/` (đổi: `--du-lieu` hoặc biến `TK_DU_LIEU`): `trang_khach.sqlite3` + `da<số dự án>/<mã ảnh>/v<bản>_{xem,nho,goc}.jpg`.
Chuyển lên VPS: chép nguyên thư mục này. Thư mục có PIN/mật khẩu (dạng băm), tên khách tự ghi: KHÔNG gửi đi đâu khác.

## Trạng thái yêu cầu sửa
`de_nghi` (khách mời đề nghị) → cô dâu chú rể `dong_y` → `moi` → studio `bat_dau` → `dang_sua` → studio tải bản sửa → `da_dang`
→ người gửi `ung` → `xong`, hoặc `chua_ung` rồi gửi yêu cầu mới (tính thêm lượt). Từ chối: `tu_choi` (kèm lời nhắn). Huỷ: `da_huy`.
Mỗi lần đổi ghi vào bảng `lich_su`.

## Máy sửa (Loop trên Mac)
`moi` -> máy nhận `dang_dung` -> nộp bản nháp `cho_duyet` (khách chưa thấy) -> studio `duyet` / `dung_lai` / `lam_tay` / `tu_choi`.
Máy gọi `/api/may/*` bằng khoá (trang quản lý > Cài đặt chung > Máy sửa). Chi tiết: `../MAY SUA/README.md`.
