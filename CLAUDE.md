# Trang khách – đọc nhanh cho mọi phiên, mọi tài khoản Claude (người dùng nói tiếng Việt, trả lời tiếng Việt)
Khách xem / chọn / góp ý ảnh cưới → máy tự sửa bằng Loop Retouch → người dùng xem, chỉnh, quyết định → đăng lại → báo khách.

## Bắt đầu (bắt buộc, theo thứ tự)
1. `python3 so.py` → việc đang dở, việc tiếp theo, đường dẫn hỏng, 3 lần ghi gần nhất.
2. Đọc `SO/QUYET_DINH.md` (điều đã chốt, đừng hỏi lại). `SO/THIET_KE.md` chỉ mở khi làm phần liên quan.
3. Đường dẫn hỏng: `python3 duong_dan.py sua`.
- Máy Windows (ổ này cắm vào laptop Windows): `python3` không có trong PATH, gọi `& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" so.py`. Trên Windows mọi đường dẫn Loop báo HỎNG là đúng (Loop chỉ chạy trên Mac).

## Cài lên máy Mac mới (người dùng đưa link GitHub cho Claude)
GitHub CHỈ có mã + sổ. Ảnh khách, cơ sở dữ liệu, mật khẩu nằm trên ổ FLYCAM (`DU_LIEU/`, `ANH_GIAO/`), KHÔNG BAO GIỜ commit (xem `.gitignore`).
Kho: https://github.com/ThanhTuan1708/trang-khach (RIÊNG TƯ). Thư mục TRANG KHACH trên ổ FLYCAM CŨNG là kho git này.
- Có ổ (thường gặp): `cd "/Volumes/FLYCAM/2 CONG CU SU KIEN/CHIA SE QR/TRANG KHACH" && git pull`, rồi bỏ qua bước 1, ở bước 3 chạy tệp .command NGAY TRÊN Ổ (không cần TK_DU_LIEU).
1. Tải mã: `git clone <link> ~/trang-khach` (kho riêng tư: cần đăng nhập GitHub, vd `gh auth login`, người dùng tự gõ).
2. Cắm ổ FLYCAM, kiểm có `/Volumes/FLYCAM/2 CONG CU SU KIEN/CHIA SE QR/TRANG KHACH/DU_LIEU/trang_khach.sqlite3`.
3. Chạy NỀN (giữ chạy, không chờ nó xong):
   `TK_DU_LIEU="/Volumes/FLYCAM/2 CONG CU SU KIEN/CHIA SE QR/TRANG KHACH/DU_LIEU" bash ~/trang-khach/"CHAY TRANG KHACH TREN MAC.command"`
   (hoặc người dùng bấm đúp tệp .command NẰM TRÊN Ổ: dùng luôn DU_LIEU cạnh nó). Tệp tự cài venv ~/.venvs/trang-khach, thư viện, cloudflared (kiểm chữ ký Cloudflare).
4. Đọc link trong `DU_LIEU/link_hien_tai.txt` rồi báo người dùng. Mật khẩu quản lý: dòng "Mật khẩu" trong `DU_LIEU/may_chu_nhat_ky.txt`: KHÔNG chép vào chat/sổ, chỉ chỉ chỗ cho người dùng tự mở.
5. Thử: `~/.venvs/trang-khach/bin/python TRANG/thu.py` phải ĐẠT hết.
Mã sửa trên Mac thì commit + push về GitHub (khi người dùng bảo); bản mã trên ổ có thể cũ hơn GitHub.

## Mỗi lần làm
1. TRƯỚC: `python3 so.py mo "định làm gì | file"`.
2. SAU: `python3 so.py ghi "việc | vì sao | file: hàm | đã thử | chưa xong"` rồi `python3 so.py dong SỐ`.
   Ghi cả cách thử THẤT BẠI. Chưa kiểm chứng thì không ghi là xong.
3. Người dùng chốt điều gì: thêm vào `SO/QUYET_DINH.md` ngay.
Không có sổ nào khác: bộ nhớ riêng của một tài khoản Claude thì tài khoản khác không đọc được.

## Thư mục
- `TRANG/` = trang khách + trang quản lý (máy chủ Python). Thử: `python3 TRANG/thu.py`.
- `CHAY TRANG KHACH TREN MAC.command` = bấm đúp trên Mac: venv ~/.venvs/trang-khach + cloudflared + máy chủ + đường hầm, in link (xem `HUONG DAN CHAY TREN MAC.txt`). Trên Windows: chạy tay `may_chu.py --nghe 127.0.0.1` + `cloudflared tunnel --url http://127.0.0.1:8100`; nhật ký máy chủ GHI NỐI (>>) vào DU_LIEU/may_chu_nhat_ky.txt để không mất dòng mật khẩu.
- `ANH_GIAO/` = ảnh khách giao (chỉ đọc, đừng ghi đè).
- `MAY SUA/` = máy sửa chạy trên Mac, tự gọi ra trang lấy việc, dựng bằng bản sao Loop. Thử không cần Loop: `python3 "MAY SUA/thu_may.py"`.
- `THU SUA/` = bộ thử 20 ảnh (cần Mac + Loop + ổ SAMSUNG DO).

## Luật
- KHÔNG ghi cứng đường dẫn phần mềm ngoài: luôn `duong_dan.lay("mã")`. Phần mềm mới: thêm vào `duong_dan.json`.
- Không sửa code Loop Retouch; không ghi vào dữ liệu của nó (làm trên bản sao). Không ghi đè ảnh gốc.
- Không sửa công cụ QR đang dùng ở `../he-thong` (dùng ở tiệc); cần gì thì chép sang đây.
- Ra Internet (từ 05/12/2026, đường hầm Cloudflare): trang quản lý BẮT BUỘC mật khẩu; trang khách không PIN do người dùng chọn (xem SO/QUYET_DINH.md). Selfie không lưu.
- Không ghi mật khẩu, PIN, số điện thoại, tên khách vào sổ.
- Không commit / push / xoá dữ liệu khi chưa được bảo.
