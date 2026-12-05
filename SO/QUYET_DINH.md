# QUYẾT ĐỊNH (mới nhất ở trên)
## Người dùng ĐÃ CHỐT
- 05/12/2026 · Trang khách: mỗi thư mục con = một ALBUM, tên album = TÊN THƯ MỤC GỐC (người dùng bỏ tên theo chủ đề; ô đặt tên vẫn còn trong trang quản lý). Bấm ảnh bìa -> lướt xuống khối album; bấm album -> lướt xuống ảnh của album đó. Phải dùng tốt trên điện thoại.
- 05/12/2026 · Ảnh bìa trang + bìa album dùng ảnh cô dâu chú rể đẹp nhất (studio đổi được trong thẻ "Ảnh bìa & album").
- 05/12/2026 · ĐƯA TRANG KHÁCH RA INTERNET bằng đường hầm Cloudflare (cloudflared ở C:\Users\<user>\cloudflared\) chạy từ laptop Windows; trang chỉ mở được khi laptop bật + máy chủ chạy. Lâu dài vẫn là VPS.
- 05/12/2026 · BẬT LẠI mật khẩu trang quản lý /quan-ly (thay quyết định bỏ mật khẩu 04/12) vì đã ra Internet.
- 05/12/2026 · Trang khách GIỮ KHÔNG PIN khi ra Internet (người dùng chọn sau khi được báo: ai có link là xem hết ảnh). Luật "chưa có PIN thì không mở ra Internet" được người dùng bỏ qua cho trang khách; trang quản lý vẫn bắt buộc mật khẩu.
- 05/12/2026 · Trang web studio (giới thiệu) đưa lên Vercel (dự án loopproduction, tên miền loopproduction.vn đang chờ trỏ DNS ở Tenten).
- 04/12/2026 · Yêu cầu sửa trên trang TỰ ĐỘNG gửi ngay vào mục "Góp ý khách" của Loop Retouch (cách 1): máy sửa được GHI vào `<dự án Loop>/gop_y_khach.json` (chỉ thêm yêu cầu mới, đúng dạng tệp nhập của Loop, không xoá/sửa góp ý cũ, không nhân đôi). Ngoại lệ duy nhất của luật "chỉ đọc Loop"; mọi dữ liệu Loop khác vẫn chỉ đọc.
- 04/12/2026 · Lọc ảnh của cô dâu chú rể và khách mời GỘP THÀNH MỘT trang, KHÔNG cần PIN: mở link là xem hết ảnh, lọc bằng khuôn mặt / bằng ảnh, khen, yêu cầu sửa (gửi thẳng studio), đặt in. Đã làm thành cài đặt dự án đổi được: `can_pin` (mặc định 0), `cho_cdcr_duyet` (mặc định 0), `khach_xem` dự án mới = tat_ca. Link cô dâu chú rể vẫn có, không PIN, chỉ thêm quyền chọn ảnh album.
- 04/12/2026 · Khung "yêu cầu sửa" có thêm ĐẶT IN ẢNH cho khách: lưu họ tên, SĐT, cỡ ảnh, số lượng, cách nhận (tại tiệc / tại studio / giao tận nơi + địa chỉ), ghi chú. Bảng giá in mặc định 13x18 = 5.000đ (theo bảng giá Loop), đổi trong Cài đặt chung.
- 04/12/2026 · Thanh toán: CHỈ CẦN QR SỐ TÀI KHOẢN (VietQR, tiền vào thẳng tài khoản studio, không cổng thanh toán). Xác nhận tiền vào: GIẢ LẬP (thông báo đã nhận + số tiền qua ngân hàng) cho demo; studio bấm "Đã nhận tiền"; sau này nối dịch vụ báo biến động số dư qua /api/ngan-hang/bao-co.
- 04/12/2026 · Trang khách là MỘT DỊCH VỤ của trang web studio (cùng máy chủ, có mục "Ảnh cưới" trên trang studio).
- 04/12/2026 · Lọc ảnh bằng ảnh đưa vào: CẢ HAI (có mặt người -> tìm ảnh có người đó; không -> tìm ảnh giống) + quét khuôn mặt bằng camera để lọc. Cho cài opencv-python-headless trên máy Windows để thử.
- 04/12/2026 · Làm thêm TRANG WEB STUDIO (giới thiệu, album, bảng giá, liên hệ) và trang khách: dựng SÁT bố cục / cảm giác haydaymedia.vn, nhưng nội dung, logo, ảnh, chữ là của Loop (không chép của HayDay). Logo + bảng giá: E:\WEB (Bang-gia-Loop-Production, 01..05, particularLoop.png).
- 04/12/2026 · Cho tải phông Cormorant Garamond (OFL) từ Google Fonts, để trong thư mục trang (chạy không cần Internet).
- 04/12/2026 · Ảnh trang studio: tạm dùng ảnh mẫu (mau hinh + ảnh bìa bảng giá); PHẢI thay bằng ảnh khách đã đồng ý trước khi đưa lên mạng.
- 04/12/2026 · Giao diện trang web làm theo PHONG CÁCH haydaymedia.vn + hacchic.group (thay cho "giữ thiết kế công cụ QR"): ảnh bìa tràn màn hình, chữ có chân sang trọng viết hoa giãn chữ, nền trắng + xanh bạc hà nhạt, nút đen chữ hoa, lưới ảnh kiểu tạp chí, khối xanh rêu đậm. Chỉ mượn phong cách, KHÔNG chép logo, chữ, ảnh của họ.
- 04/12/2026 · Người dùng chỉ cho ĐỌC phần mềm (E:\31 ANH) để phân tích; trang web phải nối được với Loop chạy trên máy Mac (máy sửa trên Mac tự gọi ra trang lấy việc).
- 04/12/2026 · Dựng trang khách T1 NGAY, không chờ xong bộ thử 20 ảnh (bộ thử cần Mac + Loop, đang làm trên laptop Windows). Ảnh sửa ở T1 do chủ studio xuất từ Loop rồi thả vào; bộ thử 20 ảnh vẫn làm tiếp khi ổ cắm lại Mac.
- 04/12/2026 · Cho thử sửa 20 ảnh, ĐIỀU KIỆN: không ảnh hưởng Loop đang làm (máy sửa luôn nhường Loop).
- 04/12/2026 · Quan trọng nhất: mọi thứ TỰ ĐỘNG; người dùng xem được, chỉnh sửa được và là người quyết định.
- 04/12/2026 · Đường dẫn phần mềm có thể đổi: phải dễ sửa. → `duong_dan.json` + `duong_dan.py`.
- 04/12/2026 · Phải có sổ để mọi phiên, mọi tài khoản Claude tiếp tục được ngay. → `CLAUDE.md`, `so.py`, `SO/`.
- 04/12/2026 · Trang khách tạm chạy trên máy Mac này để thử; lâu dài thuê VPS.
- 04/12/2026 · Phần mềm chỉnh ảnh là Loop Retouch trong SAMSUNG DO/3 PHAN MEM/31 ANH; trang giữ thiết kế công cụ QR.
- 04/12/2026 · Khách mời tìm ảnh bằng khuôn mặt, thả khen, góp ý; sửa xong thì đăng lại và báo khách.
- 04/12/2026 · BỎ HẲN mật khẩu trang quản lý /quan-ly (người dùng chốt sau khi được báo khách cùng Wi-Fi vào được). Không thêm lại khi chưa được bảo. Bản cũ: TRANG/_BAN_CU/truoc_bo_mat_khau_20261204/.
- 04/12/2026 · BỎ chức năng "Ảnh giống" trên trang khách (nút trong khung xem ảnh, nút trong hộp chọn mặt, tìm-giống khi ảnh không có mặt). Tìm bằng ảnh chỉ còn tìm theo khuôn mặt. Bản cũ: TRANG/_BAN_CU/truoc_bo_anh_giong_20261204/.

## ĐỀ XUẤT của Claude, người dùng CHƯA chốt (làm thành cài đặt đổi được)
- Duyệt mọi ảnh trước khi khách thấy; sau mới cho loại sửa nhẹ tự gửi.
- (THAY BẰNG quyết định gộp trang 04/12: mặc định gửi thẳng studio, xem tất cả ảnh; cách cũ còn là cài đặt) Khách mời chỉ đề nghị sửa, cô dâu chú rể đồng ý mới vào hàng; mặc định chỉ xem ảnh có mặt mình.
- Góp ý = nút có sẵn + khoanh vùng + ghi chú; đợt đầu không gửi ảnh cho Claude.
- 2 lượt sửa mỗi ảnh; có bộ đếm theo gói.

## CÒN HỎI
- "Khen thưởng" là lời khen hay tặng tiền? (đang hiểu: lời khen)
- Số ảnh mỗi đám, số đám mỗi tháng, giữ ảnh bao lâu? Khách hay yêu cầu sửa gì nhất?
