# MAY SUA – máy sửa ảnh chạy trên Mac, nối trang khách với Loop Retouch

Trang KHÔNG gọi vào Mac. Máy sửa trên Mac **tự gọi ra trang** (bằng khoá riêng) để lấy việc, dựng bản nháp bằng
**bản sao** Loop trong "lồng" macOS, rồi nộp lại. Studio duyệt trong trang quản lý mới tới khách.

```
Khách góp ý (nút + vùng) -> trang: "moi" -> máy nhận: "dang_dung" -> ghép ảnh giao <-> RAW + phiên chỉnh Loop
  -> quy đổi nút thành bước đổi thông số (có giới hạn) -> dựng bằng bản sao Loop -> tự kiểm
  -> nộp bản nháp: "cho_duyet" (khách chưa thấy) -> studio: Duyệt / Dựng lại nhẹ-mạnh hơn / Tự làm tay / Không sửa
```

## Cài lần đầu (trên Mac)
1. Trang quản lý > Cài đặt chung > Máy sửa > **Tạo khoá mới**.
2. Chép `cau_hinh.mau.json` thành `cau_hinh.json`, điền `dia_chi` (vd `http://192.168.1.10:8100`) và `khoa`. KHÔNG ghi khoá vào sổ.
3. `python3 ../duong_dan.py` phải báo ĐÚNG cho `loop_retouch`, `python_retouch`, `du_lieu_retouch` (ổ đổi chỗ: `duong_dan.py sua`).
4. `python3 may_sua.py xem` -> Loop rảnh không, nối được trang không, đọc được bao nhiêu phiên Loop.
5. `python3 may_sua.py mot` -> làm thử 1 việc. Ổn thì `python3 may_sua.py` (chạy mãi; Ctrl + C dừng).

## Tệp
| Tệp | Việc |
|---|---|
| `may_sua.py` | vòng chính: nhịp, chờ Loop rảnh 10 phút, nhận việc, ghép, dựng, tự kiểm, nộp / báo CHỜ / báo làm tay |
| `nhuong.py` | chốt nhường Loop (chép từ THU SUA/chay.py, đã chạy thật): Loop/Evoto dùng CPU, đang xuất, đang học, bộ nhớ |
| `ghep.py` | ảnh giao -> RAW + phiên chỉnh: theo TÊN, rồi theo NỘI DUNG (dấu vân 32x32, áp xoay/phóng của phiên) |
| `quy_doi.py` | nút -> bước đổi thông số Loop (BUOC, GIOI_HAN), vùng khoanh -> ts["xoa"] trên ảnh gốc (tính ngược cat_xoay) |
| `dung.py` | chạy bằng python của Loop, trên `ban_sao/`, trong `long.sb`: lấy giá trị thật bằng `ca.doc_tham_so`, dựng 2048 px |
| `long.sb` | lồng: không mạng, không ghi vào Loop / dữ liệu Loop, không chạy osascript / open |
| `thu_may.py` | thử không cần Loop: quy đổi, ghép, cả vòng với máy chủ thật (Loop giả + Pillow) – 29 mục |

## Máy KHÔNG tự làm (báo studio làm tay)
Mở mắt, ghép mặt, việc khác (mức C); xoay thẳng (không biết góc); ảnh giao là bản studio sửa tay;
không chắc ảnh gốc (giống nhất < 0,80 hoặc không bỏ xa ảnh thứ hai); ảnh có khung cắt riêng (cat_w/cat_h) mà có vùng xoá.

## CHƯA kiểm với Loop thật (viết trên Windows 04/12/2026)
- `dung.py` chưa chạy lần nào (cách gọi Loop chép từ THU SUA/sua.py đã chạy 1/20). Lần đầu có thể phải sửa.
- Số bước đổi (BUOC) lấy từ bộ thử 20 ảnh, chưa được chủ studio chấm.
- Ghép theo nội dung đã thử bằng ảnh tổng hợp; chưa thử với ảnh Loop thật (anh_nho có thể khác chiều xoay EXIF).
- Bản nháp là ảnh 2048 px (đủ cho khách xem/tải); bản đầy đủ in album: chưa làm.
