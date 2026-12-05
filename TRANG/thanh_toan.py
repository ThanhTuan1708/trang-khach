# -*- coding: utf-8 -*-
"""THANH TOÁN BẰNG MÃ QR CHUYỂN KHOẢN (chuẩn VietQR / NAPAS 247) - không qua cổng thanh toán, không phí.

- Trang tạo mã QR chứa: ngân hàng + số tài khoản studio + SỐ TIỀN + NỘI DUNG (mã đơn LPxxxxxx).
  Khách mở app ngân hàng bất kỳ, quét là điền sẵn hết, chỉ việc xác nhận.
- Xác nhận đã nhận tiền (máy chủ không tự đọc được tài khoản ngân hàng):
    * GIẢ LẬP (mặc định): bấm nút "giả lập ngân hàng báo có" -> trang khách hiện đã nhận tiền. Chỉ để thử / demo.
    * Studio tự xem app ngân hàng rồi bấm "Đã nhận tiền" trong trang quản lý.
    * Sau này nối dịch vụ báo biến động số dư (Casso, SePay...): họ gọi /api/ngan-hang/bao-co kèm nội dung + số tiền,
      máy chủ tìm mã đơn trong nội dung và tự xác nhận.
Mã ngân hàng (BIN) theo danh sách NAPAS; kiểm lại trong app ngân hàng nếu thêm ngân hàng mới."""
import re

# (mã BIN, tên ngắn, tên đầy đủ)
NGAN_HANG = [
    ("970436", "Vietcombank", "Ngân hàng TMCP Ngoại thương Việt Nam"),
    ("970415", "VietinBank", "Ngân hàng TMCP Công thương Việt Nam"),
    ("970418", "BIDV", "Ngân hàng TMCP Đầu tư và Phát triển Việt Nam"),
    ("970405", "Agribank", "Ngân hàng Nông nghiệp và Phát triển Nông thôn"),
    ("970407", "Techcombank", "Ngân hàng TMCP Kỹ thương Việt Nam"),
    ("970422", "MB Bank", "Ngân hàng TMCP Quân đội"),
    ("970416", "ACB", "Ngân hàng TMCP Á Châu"),
    ("970432", "VPBank", "Ngân hàng TMCP Việt Nam Thịnh Vượng"),
    ("970423", "TPBank", "Ngân hàng TMCP Tiên Phong"),
    ("970403", "Sacombank", "Ngân hàng TMCP Sài Gòn Thương Tín"),
    ("970441", "VIB", "Ngân hàng TMCP Quốc tế Việt Nam"),
    ("970437", "HDBank", "Ngân hàng TMCP Phát triển TP.HCM"),
    ("970443", "SHB", "Ngân hàng TMCP Sài Gòn – Hà Nội"),
    ("970426", "MSB", "Ngân hàng TMCP Hàng Hải"),
    ("970448", "OCB", "Ngân hàng TMCP Phương Đông"),
    ("970431", "Eximbank", "Ngân hàng TMCP Xuất Nhập khẩu Việt Nam"),
    ("970440", "SeABank", "Ngân hàng TMCP Đông Nam Á"),
    ("970449", "LPBank", "Ngân hàng TMCP Lộc Phát Việt Nam"),
    ("970428", "Nam A Bank", "Ngân hàng TMCP Nam Á"),
]
TEN_NGAN_HANG = {b: t for b, t, _ in NGAN_HANG}
MA_DON = re.compile(r"LP[A-Z0-9]{6}")          # mã trong nội dung chuyển khoản


def _o(id_, gia_tri):
    """Một ô EMVCo: mã 2 số + độ dài 2 số + giá trị."""
    gia_tri = str(gia_tri)
    if len(gia_tri) > 99:
        raise ValueError("ô QR dài quá")
    return "%s%02d%s" % (id_, len(gia_tri), gia_tri)


def crc16(s):
    """CRC-16/CCITT-FALSE (đa thức 0x1021, bắt đầu 0xFFFF) - chuẩn EMVCo dùng cho ô 63."""
    crc = 0xFFFF
    for b in s.encode("utf-8"):
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return "%04X" % crc


def khong_dau(s):
    """Nội dung chuyển khoản: chỉ chữ không dấu + số + dấu cách (app ngân hàng nào cũng nhận)."""
    import unicodedata
    s = unicodedata.normalize("NFD", s or "").replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Za-z0-9 ]", "", s).strip()[:50]


def vietqr(bin_, so_tk, so_tien, noi_dung):
    """Chuỗi QR VietQR chuyển khoản tới tài khoản, có sẵn số tiền + nội dung (quét bằng app ngân hàng)."""
    if not re.fullmatch(r"\d{6}", bin_ or ""):
        raise ValueError("Mã ngân hàng không hợp lệ")
    if not re.fullmatch(r"[0-9A-Za-z]{4,19}", so_tk or ""):
        raise ValueError("Số tài khoản không hợp lệ")
    tk = _o("00", "A000000727") + _o("01", _o("00", bin_) + _o("01", so_tk)) + _o("02", "QRIBFTTA")
    s = _o("00", "01") + _o("01", "12" if so_tien else "11") + _o("38", tk) + _o("53", "704")
    if so_tien:
        s += _o("54", str(int(so_tien)))
    s += _o("58", "VN")
    nd = khong_dau(noi_dung)
    if nd:
        s += _o("62", _o("08", nd))
    s += "6304"
    return s + crc16(s)


def doc_vietqr(s):
    """Đọc ngược chuỗi QR (dùng để tự kiểm). Trả dict mã ô -> giá trị (ô 38, 62 đọc lồng)."""
    if crc16(s[:-4]) != s[-4:]:
        raise ValueError("sai CRC")
    kq, i = {}, 0
    while i < len(s):
        k, n = s[i:i + 2], int(s[i + 2:i + 4])
        kq[k] = s[i + 4:i + 4 + n]
        i += 4 + n
    return kq


def tien(n):
    """50000 -> '50.000đ'."""
    return "{:,}".format(int(n)).replace(",", ".") + "đ"
