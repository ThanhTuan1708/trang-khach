# VIỆC TIẾP THEO (làm từ trên xuống)
- Trang web studio (E:\WEB\website): người dùng duyệt giao diện; THAY ẢNH MẪU bằng ảnh khách đã đồng ý trước khi đưa lên mạng; bổ sung video, mạng xã hội, tên miền nếu có.
- Trên Mac: chạy trang (`TRANG/may_chu.py`, venv riêng + Pillow) và máy sửa (`MAY SUA/`, xem README): `may_sua.py xem` rồi `may_sua.py mot` lúc Loop rảnh. dung.py chưa chạy với Loop thật -> lần đầu có thể phải sửa; ghi kết quả vào sổ.
- Chủ studio chấm bản nháp của máy (đẹp chưa) -> chỉnh số bước trong `MAY SUA/quy_doi.py` (BUOC); loại nào đạt đều thì đổi quyền sang "Tự gửi".
- Tìm mặt đã chạy (Windows, opencv 5.1): thử trên Mac (venv riêng + opencv-python-headless) và đo RAM khi cạnh Loop.
- Quét camera trực tiếp cần HTTPS: có ở bước T2/T3 (đường hầm + tên miền) hoặc VPS; trong Wi-Fi T1 trang tự dùng chụp 1 tấm.
- Dữ liệu khuôn mặt: thêm nút xoá + hạn tự xoá trong trang quản lý (tài liệu bàn giao yêu cầu).
- Hỏi người dùng: dữ liệu khuôn mặt khi lên VPS (tài liệu ghi "chỉ ở máy studio" nhưng sơ đồ đặt tìm mặt trên VPS).
- Thử sửa 20 ảnh thật (V1, cần Mac + ổ SAMSUNG DO / DEN).
- Bản đầy đủ cho ảnh album (máy xuất cỡ gốc khi studio duyệt), thông báo khách (Zalo / email), sao lưu DU_LIEU.
