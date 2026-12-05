# NHẬT KÝ (mới nhất ở trên)
## TK-035 · 05/12/2026 12:56 · Mac làm máy chủ + mã lên GitHub
- Vì sao: người dùng mang ổ FLYCAM sang Mac, muốn đưa link GitHub cho Claude ở Mac tự cài
- Ở đâu: kho RIÊNG TƯ github.com/ThanhTuan1708/trang-khach (thư mục TRANG KHACH là kho git, tạo kho qua Chrome); .gitignore chặn ANH_GIAO, DU_LIEU*, ảnh, sqlite, nhật ký, MAY SUA/cau_hinh.json (khoá máy sửa), THU SUA/viec.json (tên khách trong đường dẫn); .gitattributes eol=lf; tệp .command chmod +x trong git; .command nhận TK_DU_LIEU + --du-lieu; kho.thu_muc_anh dò lại thư mục ảnh khi đổi máy; khach.html bỏ zmNet
- Đã thử: thu.py 161/161; bash -n; soát git grep tên khách/khoá: sạch, 71 tệp; push main thành công, trang GitHub hiện Private
- Chưa xong: CHƯA chạy thật trên Mac; zoom vẫn bản 2048 px (chờ người dùng chọn ảnh gốc)

## TK-034 · 05/12/2026 12:51 · Chuẩn bị chuyển ổ sang Mac làm máy chủ
- Vì sao: người dùng mang ổ FLYCAM (exFAT) sang Mac
- Ở đâu: 'CHAY TRANG KHACH TREN MAC.command' (python3.9+ -> venv ~/.venvs/trang-khach, Pillow/numpy/opencv-headless, cloudflared tải từ GitHub chỉ dùng khi codesign Developer ID Cloudflare, duong_dan.py sua, caffeinate -ims, máy chủ 127.0.0.1:8100 ghi nối nhật ký, đường hầm, in link vào DU_LIEU/link_hien_tai.txt, trap tắt cả khi đóng), 'HUONG DAN CHAY TREN MAC.txt'; kho.py: Kho.thu_muc_anh (dò lại thư mục ảnh theo đuôi đường dẫn khi ổ đổi máy), anh.nhap dùng nó; khach.html: BỎ zmNet — trước đó báo sai 'phóng to tải ảnh gốc': /tai thực ra trả bản 2048 px
- Đã thử: đã thử: thu.py 161/161 (mục mới ổ đổi máy); bash -n tệp .command; phần in link chạy thử đúng; mã parse được với Python 3.9; đã dừng máy chủ + đường hầm Windows, wal_checkpoint(TRUNCATE), integrity_check ok. Thất bại: chèn regex qua heredoc mất dấu \\ -> sửa bằng Edit
- Chưa xong: CHƯA chạy thật trên Mac (Windows không thử được codesign/caffeinate); phóng to vẫn dùng bản 2048 px — hỏi người dùng có cho phóng bằng ảnh gốc độ phân giải đầy đủ không

## TK-033 · 05/12/2026 12:42 · Ảnh bìa P1452719 + phóng to ảnh + nút lên đầu trang
- Vì sao: người dùng yêu cầu
- Ở đâu: kho.py: dat_anh_bia nhận 'tam' (0-100, tâm ngang ảnh bìa), bia_quan_ly/bia_khach trả tam; quan-ly.html: ô 'Tâm ảnh bìa'; khach.html: veBia đặt object-position theo tam + lớp chu-trai/chu-phai (màn ≥900px chữ sang phía không có cô dâu chú rể), ZM/zmAp/zmGioi/zmDat/zmVe/zmNet (chụm 2 ngón, chạm 2 lần, lăn chuột, nút kính lúp vZoom, phím + - 0 Esc, kéo khi đã phóng, tối đa 5x, phóng >=1.6x thì tải ảnh gốc /tai cho nét), cử chỉ chuyển sang pointer events (stage touch-action none, vuốt đổi ảnh chỉ khi chưa phóng), nút #lenDau hiện khi cuộn > 1.1 màn hình
- Đã thử: đã thử: thu.py 160/160; giả lập điện thoại CDP (thu_zoom.mjs): nút ẩn lúc đầu/hiện khi xuống/bấm về 0, chạm 2 lần -> scale 2.5 + tải ảnh gốc, kéo -> translate, chạm 2 lần -> về, chụm -> scale 4, vuốt -> đổi ảnh; máy tính: lăn chuột phóng theo con trỏ. Lần đầu bìa ngang trên máy tính chữ đè lên mặt cặp đôi đang hôn -> sửa bằng chu-trai
- Chưa xong: chưa thử trên máy thật; ảnh gốc mỗi tấm vài MB qua đường hầm có thể chậm

## TK-032 · 05/12/2026 12:15 · Album: tên = tên thư mục gốc; bấm bìa -> album; bấm album -> ảnh; tối ưu điện thoại
- Vì sao: người dùng yêu cầu
- Ở đâu: dữ liệu: xoá tên album dự án 1 (dat_ten_bo rỗng), giữ ảnh bìa; khach.html: lechTren/cuonToi (đo thanh trên + thanh mục thật), cuonAlbum, hero lớp .di (role=button, Enter/Space, nhãn 'Xem album' + vạch chạy, tôn trọng prefers-reduced-motion), chonBo cuộn tới #tieu hoặc #bst, nút 'Chọn album khác', CSS .bia display:block (span nội dòng làm mất aspect-ratio 4:5 -> thẻ cao bất thường, chữ bị đè), object-position 50% 25%, hero 86svh
- Đã thử: đã thử: thu.py 158/158; máy tính qua đường hầm; điện thoại = Edge headless + CDP giả lập 390x844 cảm ứng (kịch bản Node thu_dt.mjs ở scratchpad): không tràn ngang, chạm bìa -> đỉnh album 14px dưới thanh dính, chạm album -> tiêu đề album 14px dưới thanh dính, 629 ảnh, Chọn album khác -> 2260 ảnh. THẤT BẠI: resize cửa sổ Chrome không ăn (cửa sổ phóng to); nhúng iframe bị chặn (máy chủ cấm frame - đúng); Edge --window-size=390 bị kẹp ~500px nên ảnh chụp lệch
- Chưa xong: chưa thử trên iPhone/Android thật

## TK-031 · 05/12/2026 12:06 · ẢNH BÌA do studio chọn (trang + từng album)
- Vì sao: người dùng muốn ảnh trang web dùng ảnh cô dâu chú rể đẹp nhất
- Ở đâu: kho.py: anh_bia/anh_theo_ten/dat_anh_bia/bia_quan_ly/bia_khach (cai_dat 'anh_bia_<id>' JSON {ngang, doc, bo:{thư mục: id}}); may_chu.py: /api/anh trả 'bia', GET du-an trả 'bia', POST /api/qt/du-an/<id>/anh-bia; lỗi K.Loi với POST chưa đọc thân: đọc bỏ thân ≤64KB trước khi trả lỗi (trước đây Windows thỉnh thoảng RST -> thu.py lỗi ConnectionAborted ngẫu nhiên); khach.html: veBia/biaBo dùng BIA trước, bìa album dùng ảnh 'xem'; quan-ly.html: thẻ 'Ảnh bìa & album' (gõ tên ảnh)
- Đã thử: cách chọn: chỉ mục mặt -> 2 người xuất hiện nhiều nhất = cô dâu, chú rể -> ảnh có cả hai, tối đa 3 mặt (171 ảnh) -> xem tay; đã đặt ngang DSC05449, dọc DSC05405, album DSC05450 / CUONG 1_P1399661 / DSC07626 / P1441584; thu.py 158/158 x3 lần sau sửa; qua đường hầm thấy bìa ngang + 4 bìa album
- Chưa xong: chưa xem bìa dọc trên điện thoại thật; chữ tên cô dâu chú rể đè lên ngực chú rể ở bìa ngang

## TK-030 · 05/12/2026 11:57 · Đặt TÊN ALBUM theo chủ đề
- Vì sao: người dùng bảo đổi tên 4 album theo chủ đề ảnh; tên thư mục '26 MAY 1' = ngày 26 MÁY 1 (máy ảnh), không phải tháng 5
- Ở đâu: kho.py: thu_muc_bo(), Kho.ten_bo/ds_bo/dat_ten_bo (cai_dat 'ten_bo_<id>' JSON {thư mục: tên}, để trống = tên thư mục), ds_anh trả tên hiển thị; may_chu.py: GET /api/qt/du-an/<id> thêm 'bo', POST /api/qt/du-an/<id>/ten-album; web/quan-ly.html: thẻ 'Tên album' (veTenBo)
- Đã thử: đã thử: thu.py 152/152 (7 mục album mới); qua đường hầm thấy 4 thẻ tên mới. Tên đặt (xem ảnh mẫu + giờ chụp): 26 máy 1 = Cô dâu chú rể & tiệc nhà trai, 26 máy 2 = Tiệc nhà gái, 27 máy 1 = Lễ tân hôn · Nhà trai, 27 máy 2 = Lễ vu quy · Nhà gái. Đồng hồ máy 26 MAY 2 / 27 MAY 2 sai ngày
- Chưa xong: chưa xong: thứ tự album theo tên thư mục (Lễ tân hôn đứng trước Lễ vu quy) — chưa có cách đổi thứ tự

## TK-029 · 05/12/2026 11:54 · Trang khách hiện ALBUM theo thư mục con
- Vì sao: người dùng muốn 4 album = 4 thư mục (26 MAY 1/2, 27 MAY 1/2)
- Ở đâu: kho.py: ds_anh trả thêm 'bo' (tên thư mục con, gộp khoảng trắng, không gửi đường dẫn); web/khach.html: khối #bst (thẻ bìa 4:5, tên, số ảnh), dsBo/biaBo/chonBo/veBo, biến BO lọc lưới cùng các tab (trừ kết quả tìm mặt), tab Tất cả bỏ lọc album; ảnh bìa ưu tiên ảnh album/được khen, không có thì ảnh dọc ở 1/3 album; chỉ 1 thư mục thì ẩn khối
- Đã thử: đã thử: thu.py 145/145; qua đường hầm thấy 4 thẻ 464/448/629/719 ảnh, bấm 27 MAY 1 lọc đúng 629
- Chưa xong: chưa xong: khối tên 'Album' trùng tên tab 'Album' (ảnh cô dâu chú rể chọn in) — hỏi người dùng có đổi tên không. Khởi động lại máy chủ: ghi NỐI (>>) vào DU_LIEU/may_chu_nhat_ky.txt để không mất dòng mật khẩu

## TK-028 · 05/12/2026 11:49 · Đưa trang khách ra Internet + nhập bộ ảnh đầu tiên
- Vì sao: người dùng chọn đường hầm Cloudflare từ laptop, bật lại mật khẩu /quan-ly, trang khách không PIN
- Ở đâu: TRANG/may_chu.py: Xu.qt (bật lại kiểm phiên tkqt), web/quan-ly.html (hiện lại Đổi mật khẩu + nút Ra), ảnh tải từ Drive giải nén vào ANH_GIAO/ (chỉ đọc), dự án 1 = 2260 ảnh
- Đã thử: đã thử: thu.py 145/145 ĐẠT; qua đường hầm / /c/ /k/ /quan-ly = 200, /api/qt = 401 khi chưa đăng nhập; trang /c hiện đủ 2260 ảnh. Thất bại: ghi nhật ký vào Desktop không được (Desktop nằm trong OneDrive) -> ghi vào DU_LIEU/may_chu_nhat_ky.txt
- Chưa xong: chưa xong: địa chỉ trycloudflare đổi mỗi lần chạy lại; muốn cố định cần chuyển DNS loopproduction.vn sang Cloudflare (named tunnel); chỉ mục khuôn mặt đang chạy nền

## TK-027 · 04/12/2026 21:52 · THỬ THẬT ĐẠT: yêu cầu từ điện thoại xuống Góp ý khách của Loop
- Vì sao: kiểm chứng tính năng V3
- Ở đâu: gop_y_khach.json dự án Loop S52 1
- Đã thử: yêu cầu 2 (P1410193, Sáng hơn + Thon người) gửi 21:52:06, máy ghi vào Loop 21:52:27 (21 giây), đúng nút, người gửi khách mời, Chờ sửa
- Chưa xong: chưa xem trên giao diện Loop (cần mở lại dự án S52 1)

## TK-026 · 04/12/2026 21:50 · Tạo dự án thử 3 trên trang (DU_LIEU_DEMO) từ 30 ảnh xuất Loop S52 1
- Vì sao: người dùng muốn thử yêu cầu xuống Loop trên điện thoại
- Ở đâu: THU_S52_30/ (bản chép, 1 ảnh mỗi 24 ảnh của render/S52 1)
- Đã thử: nhập 30/30; máy sửa ghép 30/30 với dự án Loop 'S52 1' (20261201214147-1a74ac)
- Chưa xong: chờ người dùng gửi yêu cầu từ điện thoại

## TK-025 · 04/12/2026 21:42 · Yêu cầu sửa trên trang tự ghi vào 'Góp ý khách' của Loop
- Vì sao: người dùng chốt cách 1 (xem QUYET_DINH)
- Ở đâu: TRANG/kho.py: cột yeu_cau.loop_gui, ds_chua_gui_loop, da_gui_loop; TRANG/may_chu.py: GET /api/may/gop-y, POST /api/may/gop-y/<id>/da-gui; MAY SUA/gop_y_loop.py (mới: quy đổi mã nút trang->Loop, ghi <DU_LIEU Loop>/du_an/<pid>/gop_y_khach.json chỉ thêm, id web-<số>); ghep.py: ứng viên có du_an; may_sua.py: gui_loop mỗi 30 s không chờ Loop rảnh, lệnh 'gop-y'
- Đã thử: thu_may.py 41/41 ĐẠT (có kiểm Loop thật đọc được tệp); trên Mac thật: yêu cầu 1 (ảnh demo mau hinh) báo chưa ghép được, thử lại mỗi 10 phút – đúng; TRANG/thu.py có 2 mục HỎNG từ trước do BỎ mật khẩu quản lý (401), không do thay đổi này
- Chưa xong: chưa thử với ảnh từ dự án Loop thật; dự án đang mở trong Loop phải mở lại mới thấy góp ý mới

## TK-024 · 04/12/2026 21:38 · bỏ Ảnh giống
- Vì sao: người dùng yêu cầu
- Ở đâu: file: TRANG/web/khach.html: xoá aGiong, mcGiong, kieu tu_dong→mat; máy không tìm mặt thì ẩn Tìm bằng ảnh. API /api/tim-anh kieu=giong ở may_chu.py VẪN CÒN (giao diện không gọi)
- Đã thử: đã thử: mở link demo, khung xem còn Khen/Yêu cầu sửa/In ảnh/Tải ảnh, không lỗi console
- Chưa xong: chưa xong: người dùng hỏi nên làm gì khi bấm nút 'Đang sửa' – đã gợi ý, chờ chốt

## TK-023 · 04/12/2026 21:26 · Mac: máy sửa chạy liên tục, tự lấy yêu cầu
- Vì sao: người dùng muốn tự động gửi xuống phần mềm
- Ở đâu: MAY SUA/BAT MAY SUA.command (bấm đúp: caffeinate + venv trang-khach + may_sua.py)
- Đã thử: đã bật trong tab Terminal, in 'Loop rảnh, đếm giờ'
- Chưa xong: quyền mặc định vẫn Chờ duyệt; dừng khi tắt máy/rút ổ, chưa có tự bật khi khởi động

## TK-022 · 04/12/2026 21:25 · Mac: chạy may_sua.py mot lần đầu với Loop thật
- Vì sao: thử bước 8
- Ở đâu: MAY SUA/may_sua.py
- Đã thử: 21:25 nhận việc 1 (377A0008.jpg, dự án demo E:\2 CONG CU SU KIEN\mau hinh, Sáng hơn) -> 'cần làm tay: không chắc ảnh gốc (giống nhất 0.54, thứ hai 0.54)' – đúng thiết kế vì ảnh demo không nằm trong dự án Loop; chưa tới bước dựng (dung.py) nên chưa có dung.log
- Chưa xong: cần thử với dự án tạo từ ảnh xuất của một dự án Loop đã học xong

## TK-021 · 04/12/2026 21:20 · bỏ mật khẩu trang quản lý
- Vì sao: người dùng yêu cầu bỏ hẳn
- Ở đâu: file: TRANG/may_chu.py: Xu.qt() luôn cho qua; web/quan-ly.html: ẩn nút Đăng xuất + mục Đổi mật khẩu
- Đã thử: đã thử: chạy máy chủ thử, gọi /api/qt/tong không cookie → 200
- Chưa xong: lưu ý: python3 homebrew thiếu PIL, chạy bằng /usr/bin/python3; thu.py chưa chạy lại

## TK-020 · 04/12/2026 21:14 · Mac: máy sửa nối được trang 8110
- Vì sao: khoá máy tạo thẳng trong DU_LIEU_DEMO (cai_dat khoa_may_bam) theo yêu cầu người dùng, không qua trang quản lý
- Ở đâu: MAY SUA/cau_hinh.json
- Đã thử: may_sua.py xem: Loop rảnh, Trang nối được, đọc 2933 phiên Loop
- Chưa xong: chưa chạy may_sua.py mot (chờ có yêu cầu sửa trên trang khách)

## TK-019 · 04/12/2026 21:12 · may_sua.py: báo rõ khi khoá trong cau_hinh.json còn là chữ mẫu
- Vì sao: trước đây đổ UnicodeEncodeError khó hiểu
- Ở đâu: MAY SUA/may_sua.py: doc_cau_hinh
- Đã thử: may_sua.py xem in câu báo; thu_may.py 29/29 ĐẠT
- Chưa xong: người dùng chưa lưu khoá thật vào cau_hinh.json (tệp vẫn 21:10)

## TK-018 · 04/12/2026 21:11 · Mac: đặt đường dẫn Loop sang SAMSUNG DO, tạo venv trang-khach, chạy trang cổng 8110, tạo MAY SUA/cau_hinh.json
- Vì sao: chuẩn bị chạy máy sửa trên Mac
- Ở đâu: duong_dan.json (loop_retouch, loop_culling), MAY SUA/cau_hinh.json
- Đã thử: venv Python 3.15.2: pillow 13.0.0, numpy 2.5.5, opencv 5.1.0 có sẵn bản dựng sẵn; trang chạy, /quan-ly trả 200; may_sua.py xem báo 'Loop: rảnh' rồi đổ lỗi UnicodeEncodeError vì khoá còn là chữ mẫu tiếng Việt
- Chưa xong: chưa có khoá máy sửa (cần mật khẩu quản lý của người dùng); trên Windows loop_* sẽ báo HỎNG là đúng

## TK-017 · 04/12/2026 21:01 · trả lại bảng màu cũ (xanh rêu #295338, bạc hà #F1F8F3), chỉ điểm nhấn dùng cam vàng logo
- Vì sao: người dùng: quay lại giao diện cũ, chỉ đổi các điểm nhấn như nút sổ menu
- Ở đâu: E:\WEB\website\chung.css: trả 25 chỗ về mã cũ theo ngữ cảnh (kể cả khung xem ảnh lớn của phiên kia: #0B0F0D, #C9D6CD); giữ cam: --la #CE8F22, --cam-chu #8F5F0E, nút sổ menu (trước #4DAA57), nút Zalo nổi + nhịp, chạm nút điện thoại; TRANG/web/khach.html: 7 chỗ về cũ, giữ --leaf cam (nút đang bật trong khung xem, khung quét mặt); quan-ly.html: 5 chỗ về cũ, giữ --gold cam
- Đã thử: Edge headless đo màu thật: menu rgb(41,83,56), nền khối rgb(241,248,243), nút sổ menu rgb(206,143,34), nhãn TẶNG KÈM rgb(143,95,14); ảnh chụp: thẻ Signature xanh, nút Zalo cam, nút gọi điện (phiên kia thêm) xanh; không lỗi JS; không còn mã màu bảng mới ngoài điểm nhấn
- Chưa xong: giữ bố cục logo trái / menu phải (không thuộc phần màu)

## TK-016 · 04/12/2026 20:58 · đổi bảng màu theo logo, vàng cam hơn 15%
- Vì sao: người dùng yêu cầu
- Ở đâu: E:\WEB\website\chung.css (38 chỗ + biến --cam-chu), TRANG/web/khach.html (9), quan-ly.html (7); logo đo được: kem #F0F0C8 HSL(60,57,86), than #101820; lệch vàng cam 15%: sắc độ 60 -> 51 độ, độ đậm x1,15 -> kem nền #F9F5E1, kem logo #F3ECC4, viền #E4DBA9, màu chính than #101820, nền tối phụ #1B2632, nhấn cam vàng #CE8F22, nhấn sáng #EDCF82, chữ cam nhỏ #8F5F0E
- Đã thử: không còn mã xanh cũ; tương phản: chữ cam #CE8F22 trên nền sáng chỉ 2,5-2,8 nên chữ nhỏ dùng #8F5F0E (5,0-5,5), chữ than trên kem 16,3, chữ xám #696969 trên kem 5,0; Edge headless chụp trang chủ, bảng giá, chân trang, trang khách: không lỗi JS
- Chưa xong: cách hiểu 15% (xoay sắc độ + tăng độ đậm) chờ người dùng xem có ưng không

## TK-015 · 04/12/2026 20:54 · thanh trên: logo bên trái, menu bên phải
- Vì sao: người dùng yêu cầu
- Ở đâu: E:\WEB\website\xay.py: dau_trang (logo, 1 nav Menu chính, nút menu điện thoại sau cùng; giữ aria-controls của phiên kia); chung.css: .top flex space-between, .logo căn trái; TRANG/web/khach.html: .top flex, .brand căn trái, 2 nút Đã khen + Yêu cầu sửa sang phải
- Đã thử: Edge headless 1440 / 1000 / 390 px, trang studio + trang khách: logo mép trái, menu và nút mép phải, không chồng, không lỗi JS; nút menu điện thoại vẫn mở
- Chưa xong: không

## TK-014 · 04/12/2026 20:51 · đổi dòng chữ dưới tên ở đầu trang thành Wedding Journalism
- Vì sao: người dùng đổi ý (trước đó: Phóng sự cưới chuyên nghiệp)
- Ở đâu: E:\WEB\website\xay.py: dau_trang (dựng lại 7 trang); TRANG/web/khach.html: brandTop
- Đã thử: Edge headless cổng 8110: studio + trang khách, máy tính + điện thoại đều 1 dòng, không lỗi JS
- Chưa xong: không

## TK-013 · 04/12/2026 20:50 · đổi dòng chữ dưới tên ở đầu trang: Particular Loop thành Phóng sự cưới chuyên nghiệp
- Vì sao: người dùng yêu cầu
- Ở đâu: E:\WEB\website\xay.py: dau_trang (dựng lại 7 trang); TRANG/web/khach.html: brandTop; giữ Particular Loop ở chữ mô tả ẩn của ảnh logo (logo in chữ đó) và alternateName dữ liệu cấu trúc
- Đã thử: Edge headless cổng 8110: trang studio và trang khách, máy tính và điện thoại đều 1 dòng, vừa khung, không lỗi JS
- Chưa xong: không

## TK-012 · 04/12/2026 20:12 · sửa lưới Tất cả khoảnh khắc (album) + thêm Google Maps trang Liên hệ + chống lưu tạm CSS cũ
- Vì sao: người dùng báo lưới album lỗi, muốn bản đồ Google ở trang liên hệ
- Ở đâu: E:\WEB\website: chung.css (.luoi-tat img height auto, .ban-do), xay.py (bỏ hiệu ứng hiện dần trong lưới cột, khung bản đồ + nút Chỉ đường, gắn ?v=băm vào chung.css / chung.js / phong.css); TRANG/may_chu.py: CSP_STUDIO cho phép khung maps.google.com chỉ trên trang studio, CSS / JS không lưu tạm lâu
- Đã thử: Edge headless: ảnh lưới đúng tỉ lệ (323x215 ngang, 323x484 dọc), bản đồ 1052x460 máy tính, 366x340 điện thoại, không lỗi JS; trang khách vẫn không cho nhúng khung; HỎNG tìm ra: ảnh bị kéo dãn vì thuộc tính height (thiếu height auto), sửa xong vẫn hỏng vì trình duyệt giữ chung.css cũ 1 ngày -> thêm mã phiên bản
- Chưa xong: máy chủ thử bị Claude Code tắt vì máy thiếu bộ nhớ (chưa chạy lại); một phiên khác đang làm song song (TK-010, TK-011), chưa chạy lại thu.py sau thay đổi của phiên đó

## TK-011 · 04/12/2026 19:38 · Gộp trang cdcr + khách mời (bỏ PIN), đặt in ảnh, thanh toán QR VietQR + xác nhận giả lập
- Vì sao: người dùng yêu cầu 04/12
- Ở đâu: TRANG/kho.py (CAI_DAT_DU_AN can_pin/cho_cdcr_duyet/cho_dat_in, bảng don_in + thanh_toan, tao_don_in, tao_thanh_toan, xac_nhan_thanh_toan, bao_co), thanh_toan.py (mới: vietqr, crc16, NGAN_HANG), may_chu.py (/api/in, /api/thanh-toan, /api/ngan-hang/bao-co, /api/qt/thanh-toan, /api/qt/du-an/N/in, in.csv), web/khach.html (khung In ảnh, Đơn in, Thanh toán QR), web/quan-ly.html (tab Đơn in & thanh toán, Cài đặt thanh toán, gộp link)
- Đã thử: đã thử: thu.py 145/145 (38 mục mới); trình duyệt: link cdcr vào không PIN, đặt in 3 tấm 15.000đ, QR hiện + OpenCV đọc đúng chuỗi VietQR, giả lập báo có -> 'Đã nhận 15.000đ', gửi sửa+in cùng lúc, trang quản lý thấy đơn + lượt đã nhận; dọn dữ liệu thử khỏi DU_LIEU_DEMO
- Chưa xong: chưa: chưa quét QR bằng app ngân hàng thật (tài khoản demo 0000000000 là GIẢ), chưa nối dịch vụ báo có thật, mã BIN ngân hàng nên kiểm lại khi dùng thật

## TK-010 · 04/12/2026 18:20 · Tạo album demo Windows
- Vì sao: người dùng xin link demo
- Ở đâu: DU_LIEU_DEMO (65 ảnh mau hinh, máy chủ cổng 8110, thông tin vào trong DU_LIEU_DEMO/DEMO_THONG_TIN.txt)
- Đã thử: đã thử: khách mời mở được, PIN cô dâu chú rể vào được thấy 65 ảnh
- Chưa xong: cổng 8100 đang có máy chủ thử khác của phiên trước

## TK-009 · 04/12/2026 17:23 · trang studio thành nhiều trang (mỗi mục menu một trang như HayDay)
- Vì sao: người dùng muốn mỗi chức năng trên menu là một trang riêng thay vì cuộn xuống
- Ở đâu: E:\WEB\website: xay.py (dau_trang, banner, trang con), nguon/*.html (khối cắt từ bản một-trang), chung.css (thêm banner, buoc, hang-dv, luoi-tat, dai-cta, thong-tin), chung.js (khối nào có mới chạy); 7 trang: / gioi-thieu album dich-vu bang-gia anh-cuoi lien-he; TRANG/may_chu.py: trang_con, trang_con_thieu_gach (301), phục vụ chung.css / chung.js
- Đã thử: Edge headless: 7 trang mở được, không lỗi JS, mọi tệp và liên kết tham chiếu tồn tại, menu đang mở có gạch chân, bấm menu trên máy tính và điện thoại chuyển đúng trang, /album chuyển 301 sang /album/; thu.py 107/107; bản một-trang cũ lưu ở scratchpad index_1trang.html
- Chưa xong: ảnh vẫn là ảnh mẫu (phải thay trước khi lên mạng); trang Album mới có 16 ảnh mẫu; chưa có video, mạng xã hội, tên miền

## TK-008 · 04/12/2026 17:17 · trang khách thành dịch vụ của trang studio + tìm ảnh bằng ảnh đưa vào + quét khuôn mặt
- Vì sao: người dùng: trang khách là một dịch vụ của trang studio; lọc ảnh bằng ảnh đưa vào (cả mặt lẫn ảnh giống); quét khuôn mặt để lọc
- Ở đâu: TRANG/mat.py: BoMat, BoTimMat (quét nền, mat.npz, tim, kiem); anh.py: tim_giong (dấu vân + giờ chụp ±2 phút), van_tu_bytes; kho.py: id_xem_duoc, dat_van; may_chu.py: /api/tim-anh (kiểu tu_dong / mat / giong, hoặc anh=id), /api/mat/kiem, trang studio ở / (duong_dan trang_studio); web/khach.html: Quét khuôn mặt (camera, tự chụp), Tìm bằng ảnh, chọn mặt + Tìm ảnh giống, tab Kết quả, nút Ảnh giống; E:\WEB\website: mục Ảnh cưới + mở album bằng link hoặc mã; cài opencv-python-headless 5.1 (được phép); chép mo-hinh từ he-thong
- Đã thử: thu_mat.py 15/15 với 65 ảnh thật (242 khuôn mặt, quét 88 giây; mặt cô dâu ra đúng chân dung; ảnh chụp lại tìm ra tấm gốc > 0,9; khách mời không mở thêm ảnh bằng ảnh giống; ảnh gửi không lưu); thu.py 107/107; thu_may.py 29/29; Edge headless + camera giả: quét tự chụp sau ~1,4 giây ra 38 chắc + 6 có thể; mở album bằng mã từ trang studio ra /c/...; HỎNG đã sửa: ngưỡng ảnh giống 0,55 quá chặt cho cùng khoảnh khắc (đo: cùng lúc ~0,5, khác 0,3–0,4) nên thêm giờ chụp; ảnh có người không có lối tìm ảnh giống nên thêm nút; lệnh ghi sổ lỗi vì có dấu gạch đứng trong nội dung
- Chưa xong: camera trực tiếp cần HTTPS (Wi-Fi http dùng chụp 1 tấm); chưa có nút xoá / hạn tự xoá dữ liệu mặt; YuNet đôi khi nhận nhầm bàn tay là mặt; chưa thử trên Mac

## TK-007 · 04/12/2026 16:54 · trang web studio E:\WEB\website + trang khách theo bố cục HayDay
- Vì sao: người dùng muốn giao diện giống HayDay và một trang web studio có logo, bảng giá ở ổ E
- Ở đâu: E:\WEB\website: index.html (14 khu, 4 gói giá + dịch vụ thêm từ Bang-gia-Loop-Production), phong/ (Cormorant, tải từ Google Fonts), anh/ (logo trong suốt từ particularLoop.png, ảnh mẫu 2000/900px); TRANG/may_chu.py: /tinh/phong.css, phong/*.woff2, logo-*.png; TRANG/web/khach.html + quan-ly.html: phông Cormorant, màu #295338/#F1F8F3, thanh trên + chân trang có logo
- Đã thử: Edge headless chụp trang studio + trang khách trên máy tính và điện thoại: phông Cormorant nạp đúng, không lỗi JS; thu.py 107/107; đường dẫn lạ /tinh/../kho.py trả 404; HỎNG đã sửa: logo gốc nền trong suốt làm hỏng bước tách hình, số kiểu cổ của Cormorant làm giá tiền khó đọc (đổi chữ số thẳng hàng)
- Chưa xong: ảnh trang studio là ẢNH MẪU của khách thật, phải thay bằng ảnh đã được đồng ý trước khi lên mạng; chưa có video, lời nhận xét thật, mạng xã hội, tên miền; form liên hệ chỉ mở Zalo (không lưu)

## TK-006 · 04/12/2026 16:35 · nối trang với Loop trên Mac + đổi giao diện theo haydaymedia / hacchic
- Vì sao: người dùng: chỉ ĐỌC phần mềm để phân tích, trang phải nối được Loop trên Mac; đổi giao diện theo 2 trang mẫu
- Ở đâu: TRANG/kho.py: nhan_viec, nop_ban_nhap, bao_cho, bao_lam_tay, duyet, dung_lai, che_do, quyen (cột mới tự nâng cấp); may_chu.py: /api/may/*, /api/qt/may, khoa-may, duyet, dung_lai, lam_tay, bỏ thân POST chưa đọc; anh.py: van_anh (dấu vân 32x32), nhan_ban_nhap; web/khach.html viết lại giao diện; web/quan-ly.html duyệt bản nháp + Máy sửa; MAY SUA/: may_sua.py, ghep.py, quy_doi.py, nhuong.py, dung.py, long.sb, thu_may.py
- Đã thử: thu.py 107/107; thu_may.py 29/29 (quy đổi, ghép theo tên + theo nội dung kể cả xoay 6° phóng 125%, cả vòng với máy chủ thật bằng Loop giả); Edge headless chụp trang khách điện thoại + máy tính, trang quản lý duyệt bản nháp; HỎNG đã sửa: Georgia thiếu chữ tiếng Việt ('Ề' vỡ dấu) -> bỏ Georgia/Didot/Bodoni; trang quản lý không xem được bản nháp; POST không đọc thân làm lẫn kết nối giữ mở
- Chưa xong: dung.py CHƯA chạy với Loop thật (chỉ Mac); số bước BUOC chưa được chấm; chưa có phông tự phục vụ (Cormorant) nên đang dùng Times New Roman; chưa có bản đầy đủ cho album; tìm mặt (mat.py) chưa viết

## TK-005 · 04/12/2026 16:03 · đăng ký Loop ở E:\31 ANH (ổ FLYCAM)
- Vì sao: người dùng chép phần mềm vào E:\31 ANH
- Ở đâu: duong_dan.py: NOI_DO dò mọi ổ Windows, tách bằng os.pathsep, ghi json LF, in UTF-8; duong_dan.json: loop_retouch + loop_culling -> E:\31 ANH\... (đường Mac cũ giữ trong 'truoc')
- Đã thử: tim trên Windows thấy đúng 1 chỗ mỗi phần mềm trong 4,8 s, sua tự đổi, lay('loop_retouch') đúng; đọc mã Loop (CHỈ ĐỌC): lõi gọi Vision/Quartz/Foundation của macOS, cần PySide6 + opencv-contrib + rawpy, dữ liệu học ở ~/Library trên Mac -> Loop KHÔNG chạy được trên Windows
- Chưa xong: bộ thử 20 ảnh cần RAW trên SAMSUNG DO / SAMSUNG DEN (không có trên ổ FLYCAM) và Loop trên Mac; python_retouch, du_lieu_retouch chỉ có trên Mac (HỎNG trên Windows là đúng); cắm ổ lại Mac thì chạy duong_dan.py sua

## TK-004 · 04/12/2026 15:58 · dựng trang khách T1 (chưa có tìm mặt)
- Vì sao: người dùng chốt dựng T1 ngay, không chờ bộ thử 20 ảnh
- Ở đâu: TRANG/may_chu.py: tuyến API + kiểm quyền; kho.py: Kho, CHUYEN, kiem_gop_y; anh.py: nhap, nhan_ban_sua; web/khach.html, web/quan-ly.html; thu.py
- Đã thử: thu.py 77/77 ĐẠT trên Windows; Edge headless (CDP) chạy trọn vòng bằng giao diện với 65 ảnh mẫu: khách mời khoanh vùng + nút + ghi chú -> cô dâu chú rể nhập PIN, đồng ý -> studio đăng bản sửa -> giữ nút xem bản trước; không lỗi JS; HỎNG: tiện ích Claude in Chrome không kết nối sau khi đổi tài khoản; mũi tên xem ảnh và ảnh dọc trong bảng sửa che nút (đã sửa)
- Chưa xong: CHƯA viết mat.py (tìm mặt, cần opencv) nên mặc định khách mời chỉ xem ảnh mặt mình sẽ không thấy ảnh nào; CHƯA chạy trên Mac và chưa mở bằng điện thoại thật; chưa có thông báo Zalo/email; chưa có tải bản đầy đủ cho ảnh album

## TK-003 · 04/12/2026 15:34 · so.py chạy được trên Windows
- Vì sao: máy Windows (ổ SanDisk E:) không có fcntl nên so.py hỏng, không ghi sổ được
- Ở đâu: so.py: khoa (fcntl trên Mac, msvcrt trên Windows), luu ghi luôn LF, in UTF-8
- Đã thử: trên Windows với bản sao SO: xem tình trạng qua ống OK, 8 ghi + 8 mo cùng lúc ra 10 TK và 9 V không trùng không mất, không có CRLF, dong và tim đúng; HỎNG: python3 không có trong PATH Windows, phải gọi py hoặc đường dẫn đầy đủ
- Chưa xong: chưa chạy lại so.py trên Mac sau khi sửa; duong_dan.py trên Windows báo HỎNG mọi đường dẫn Mac (đúng, vì Loop chỉ có trên Mac) và TK_NOI_DO tách bằng dấu : nên không dùng được đường dẫn Windows

## TK-002 · 04/12/2026 07:57 · dựng bộ thử 20 ảnh có chốt nhường Loop, đang CHỜ Loop rảnh
- Vì sao: người dùng không muốn ảnh hưởng Loop
- Ở đâu: THU SUA/chay.py: ban, lam, cho; sua.py; chep.py; chon.py; long.sb
- Đã thử: lồng chặn ghi vào Loop / dữ liệu, mạng (máy chủ thử 200 -> 000), osascript, open; Loop bận thì việc giả bị tắt sau 2,1 s, không sót tiến trình; HỎNG: deny appleevent-send không chặn được osascript, phải chặn chạy osascript; deny signal không chặn được kill -0
- Chưa xong: CHƯA dựng ảnh nào, sua.py chưa chạy với Loop thật (có thể lỗi lần đầu); chốt chưa thử lúc Loop đang dùng GPU

## TK-001 · 04/12/2026 07:32 · dựng sổ dự án + quản lý đường dẫn tự dò
- Vì sao: người dùng cần mọi phiên, mọi tài khoản tiếp tục được; đường dẫn phần mềm có thể đổi
- Ở đâu: so.py: lam; duong_dan.py: lay, do, kiem; duong_dan.json; CLAUDE.md; SO/
- Đã thử: dữ liệu giả: mất ổ, đổi tên ổ 1 chỗ tự sửa, 2 chỗ thì hỏi, đặt nhầm bản Loop cũ bị chặn; dò ổ thật 1 giây ra đúng 1 bản; 8 lần ghi sổ cùng lúc không mất; HỎNG: grep có sẵn (ugrep) báo quá phức tạp, dùng Python
- Chưa xong: chưa rút ổ thật; chưa có trang khách, chưa nối Loop; chưa thử bằng tài khoản Claude khác

