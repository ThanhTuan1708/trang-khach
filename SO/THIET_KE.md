# THIẾT KẾ (chưa dựng – xem `so.py` để biết tới đâu)
## Hai phần tách rời
- TRANG (khách + bảng điều khiển): Python, không phụ thuộc macOS, dữ liệu gom một thư mục → chuyển VPS chỉ chép sang.
- MÁY SỬA (luôn ở Mac): chủ động gọi ra trang lấy việc, gửi ảnh mới lên. Không mở cổng vào Mac. Một ảnh mỗi lần.

## Trang T1 đã dựng (04/12/2026, xem TRANG/README.md)
- `TRANG/`: Python thư viện chuẩn + Pillow; SQLite + ảnh xem trong `DU_LIEU/` (một thư mục, chép lên VPS là chạy).
- Quyền: chủ studio = mật khẩu; cô dâu chú rể = link riêng + PIN 6 số (sai 5 lần khoá 10 phút); khách mời = link QR, phiên theo máy.
- Ảnh chỉ trả qua máy chủ sau khi kiểm quyền (khách mời "chỉ ảnh có mặt mình" = bảng thay_mat). Ảnh giao chỉ đọc.
- Góp ý = nút (`kho.NUT`, mức A/B/C) + tối đa 6 vùng khoanh (toạ độ 0..1 trên bản khách đang xem, lưu `phien_ban_goc`) + ghi chú ≤ 500 chữ.
- Bản sửa T1: chủ studio xuất từ Loop rồi tải lên trong trang quản lý (giữ tệp đầy đủ + ảnh xem). Mọi bản giữ lại, quay về được.
- Chưa có: tìm mặt (`mat.py`), thông báo Zalo/email, tải bản đầy đủ cho ảnh album.

## Nối trang <-> Loop (04/12/2026, xem MAY SUA/README.md)
- Máy sửa trên Mac gọi ra trang bằng khoá (Authorization: Bearer). API: /api/may/nhip, nhan, anh/<id>/xem, viec/<id>/nhap|cho|tay.
- Trạng thái thêm: moi -> dang_dung (máy nhận, hết 30 phút im lặng thì trả về) -> cho_duyet (bản nháp, khách KHÔNG thấy)
  -> studio: duyet (-> da_dang) | dung_lai ×hệ số (-> moi) | lam_tay (-> dang_sua) | tu_choi. Khách chỉ thấy "Studio đang sửa".
- Quyền theo từng nút (cai_dat quyen_nut): tu_gui | cho_duyet | lam_tay; mức C + xoay thẳng luôn làm tay; có ghi chú thì ít nhất chờ duyệt.
- Máy KHÔNG nhận lời khách gõ (ghi_chu): chỉ mã nút + vùng 0..1 + dấu vân ảnh.
- Quy đổi = kế hoạch "bước đổi" (quy_doi.ke_hoach) rồi áp lên giá trị THẬT do Loop tính (dung.py: ca.doc_tham_so).
- Bản máy dựng: máy nhớ thông số từng bản (MAY SUA/du_lieu/ban_may.json) để "sửa tiếp" chồng lên đúng thông số.

## Giao diện (04/12/2026)
Theo phong cách haydaymedia.vn + hacchic.group (chỉ mượn phong cách): bìa tràn màn hình, chữ có chân viết hoa giãn chữ,
trắng + xanh bạc hà #F1F6F3, xanh rêu #2E5641, nút đen góc vuông, lưới ảnh giữ tỉ lệ (2 / 3 / 4 cột). Phông: chỉ dùng phông
đủ chữ tiếng Việt (Georgia, Didot, Bodoni thiếu "Ề" -> vỡ dấu khi viết hoa).

## Vòng tự động (mỗi việc có trạng thái, ghi đĩa sau từng bước, mất điện chạy tiếp)
Góp ý → NHẬN → PHÂN LOẠI → DỰNG NHÁP → KIỂM → CHỜ DUYỆT → ĐĂNG → BÁO KHÁCH → XONG (khách bấm Ưng / Sửa tiếp)
- Lỗi, ổ chưa cắm, Loop bận: việc về CHỜ kèm lý do, đủ điều kiện tự chạy tiếp. Không bỏ rơi, không làm mò.
- Người dùng ở mọi bước: xem trước/sau, sửa thông số, dựng lại, mở trong Loop, từ chối, quay về bản cũ, tạm dừng tất cả.
- Quyền tự động theo TỪNG LOẠI sửa: `tu_gui` | `cho_duyet` | `lam_tay`. Mặc định đầu: cho_duyet.

## Ba mức sửa
A thông số (sáng, màu, da, răng) · B bán tự động (xoá vật, dáng, cắt) · C làm tay (mở mắt, ghép mặt, yêu cầu mơ hồ)

## Điều đã biết về Loop Retouch (đọc code 04/12/2026, CHƯA chạy thử)
- `loop_retouch.py`: `doc_phien(duong, da)`, `xuat_mot(duong, p, tuy_chon)`; đổi dữ liệu bằng biến `LOOP_RETOUCH_DU_LIEU`.
  Mẫu nạp chạy riêng: `../../PHOTOBOOTH/pb_loop_retouch.py`. Photobooth trỏ tới bản Loop CŨ (thiếu hang_xuat.py, tro_ly.py).
- `CAI SAN/` (màu đã học) dùng chung, không nằm trong LOOP_RETOUCH_DU_LIEU → máy sửa không được ghi vào đó.
- Loop từng chiếm 8–9,5 GB, máy 16 GB. Loop đang học Evoto / xuất → máy sửa phải nhường.

## Loop nhận việc thế nào (đọc mã 04/12/2026 trên bản E:\31 ANH, CHỈ ĐỌC, chưa chạy)
- Dữ liệu: `DU_LIEU = $LOOP_RETOUCH_DU_LIEU` hoặc `~/Library/Application Support/LoopRetouch` (loop_retouch.py ~L1638).
  `du_an/<pid>/du_an.json`, `du_an/<pid>/phien/<khoa_anh>.json` = {"duong": RAW, "ts": thông số, "cs", "luc"};
  `anh_nho/<khoa_anh>.jpg` = ảnh nhỏ 360 px của ảnh GỐC (chưa chỉnh). `khoa_anh` = sha1(đường|cỡ|mtime)[:20] (L1856).
- Dựng (như THU SUA/sua.py): `lr.doc_anh(raw)`, `lr.phan_tich_co_dem(raw)` -> mặt; `ca.doc_tham_so(ts)`; `lr.thieu_du_lieu(p)`;
  `ca.chinh(anh, mats, p, nghieng)`. Xuất thật: `lr.xuat_mot(duong, p, tuy_chon)` -> kiem_xuat.xuat (thư mục tạm, kiểm từng bước).
- Thanh trượt `_s(mã, nhãn, min, max, mặc định, bước)` trong loi_chinh_anh.py: phoi_sang −5..5 EV · nhiet_do_k 2000..12000 (5000 = giữ)
  · do_tuoi, hong_da, thon_mat, mat_to, v_line, dich_ngang, dich_doc −100..100 · quang_tham, mat_sang, trang_rang, thon_nguoi, net_mat 0..100
  · xoay −15..15° · phong 100..200 %. Xoá vật: `ts["xoa"] += [{"d": [[x, y]], "r": bán kính}]`, toạ độ 0..1 trên ảnh GỐC.
- `cat_xoay(out, p)` (L2288) = một phép affine (xoay `xoay`, phóng `phong`, dịch `dich_*`) -> tính ngược được toạ độ vùng khoanh.
  Có thêm cắt `cat_w/cat_h` (nguon_xem): chưa đọc kỹ -> kiểm bằng cách chấm điểm như THU SUA/sua.py.
- Ảnh xuất mang tên RAW (+ hậu tố `_loop` nếu cùng thư mục) và EXIF chép từ RAW (giờ chụp, máy) qua Quartz.
- BẪY: Sắp Xếp Hình mặc định vẽ lại ảnh qua canvas + đặt tên `tiền tố + số` -> MẤT tên gốc và EXIF. Ghép ảnh giao ↔ RAW phải
  theo thứ tự: tên (P1410228) -> EXIF giờ chụp + máy -> SO NỘI DUNG (ảnh nhỏ gốc, áp cat_xoay theo ts, so dạng xám chuẩn hoá).
- Loop dùng Vision/Quartz/Foundation (macOS) -> máy sửa chỉ chạy trên Mac. Trang không gọi thẳng vào Loop đang chạy.

## Bẫy
- 04/12/2026: có thêm một bản Loop ở ổ FLYCAM (`E:\31 ANH` khi cắm vào laptop Windows). Trên Windows chỉ ĐỌC được mã: lõi dùng Vision/Quartz của macOS, dữ liệu học ở ~/Library trên Mac. Chạy Loop thật luôn trên Mac. Đổi máy thì `duong_dan.py sua`.
- Ảnh giao đã cắt / xoay so với RAW → toạ độ khoanh vùng phải quy đổi.
- Sắp Xếp Hình / đổi tên làm mất liên hệ ảnh giao ↔ RAW → lập bảng mã ảnh ngay lúc nhập dự án.
- Lưu nơi ảnh gốc = mã ổ (UUID) + đường tương đối, để đổi tên ổ vẫn tìm được.
- Khách gõ chữ = dữ liệu không tin cậy: chỉ được thành thông số có giới hạn, không thành lệnh.

## Lộ trình
1 Thử sửa 20 ảnh thật trên bản sao · 2 Trang khách T1 (Wi-Fi) · 3 Nối vòng tự động · 4 T2/T3 đường hầm, rồi VPS · 5 Một đám thật
