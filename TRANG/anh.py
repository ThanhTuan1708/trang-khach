# -*- coding: utf-8 -*-
"""ẢNH: nhập thư mục ảnh giao, tạo ảnh xem (2048 px) + ảnh nhỏ, nhận bản đã sửa của chủ studio.

- Ảnh giao CHỈ ĐỌC: không ghi, không đổi tên, không chép nguyên bản. Thư mục nguồn rút đi thì trang vẫn chạy
  (trang chỉ dùng ảnh xem đã tạo trong DU_LIEU).
- Bảng mã ảnh lập ngay lúc nhập: mỗi ảnh có mã theo NỘI DUNG (băm), nên đổi tên tệp sau này vẫn khớp lại được.
- Cần Pillow."""
import base64
import hashlib
import io
import os
import re
import threading
import time

from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 250_000_000        # ảnh máy ảnh 45–100 MP vẫn mở được, chặn ảnh "bom"

CANH_XEM = 2048
CANH_NHO = 480
DUOI = (".jpg", ".jpeg", ".png")
TOI_DA_TAI_LEN = 80 * 1024 * 1024

VIEC = {}                                   # du_an -> tiến độ nhập (chỉ trong bộ nhớ)
_KHOA_VIEC = threading.Lock()


def bam_tep(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for khuc in iter(lambda: f.read(1 << 20), b""):
            h.update(khuc)
    return h.hexdigest()


def gio_chup(im):
    """Giờ chụp trong EXIF (giờ máy ảnh) -> số giây, không có thì None."""
    try:
        ex = im.getexif()
        s = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        return time.mktime(time.strptime(str(s).strip()[:19], "%Y:%m:%d %H:%M:%S")) if s else None
    except Exception:
        return None


def van_anh(im):
    """Dấu vân nội dung: ảnh xám 32x32 (base64). Máy sửa trên Mac so với ảnh gốc trong Loop để tìm lại RAW
    khi ảnh giao đã bị đổi tên / mất EXIF (Sắp Xếp Hình)."""
    return base64.b64encode(im.convert("L").resize((32, 32), Image.BOX).tobytes()).decode()


# Đo trên 65 ảnh cưới thật (04/12/2026): cùng MỘT tấm (thu nhỏ / chụp màn hình / đổi sáng) > 0,9; hai tấm cùng khoảnh khắc
# khác khung ~0,5; các tấm khác 0,3–0,4. -> chỉ so bố cục thì không phân biệt được "cùng khoảnh khắc", phải dùng thêm giờ chụp.
NGUONG_GIONG = 0.55        # giống rõ (gần như cùng một tấm)
NGUONG_TRUNG = 0.75        # coi là đúng tấm đó -> lấy giờ chụp của nó làm mốc
CUNG_LUC_GIAY = 120        # ảnh chụp trong ±2 phút quanh mốc = cùng khoảnh khắc
GIONG_TOI_DA = 60


def _vec_van(van):
    """Dấu vân (base64 32x32 xám) -> vector đã trừ trung bình, chia độ dài (so tương quan bằng tích vô hướng)."""
    b = base64.b64decode(van)
    n = len(b)
    tb = sum(b) / n
    d = [x - tb for x in b]
    do_dai = sum(x * x for x in d) ** 0.5 or 1.0
    return [x / do_dai for x in d]


def van_tu_bytes(du_lieu):
    """Ảnh khách đưa vào (bytes) -> dấu vân. Chỉ trong bộ nhớ, không lưu."""
    with Image.open(io.BytesIO(du_lieu)) as im:
        im.draft("RGB", (960, 960))                     # JPEG lớn: giải mã sẵn ở cỡ nhỏ cho nhanh
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((CANH_NHO, CANH_NHO))
        return van_anh(im)


def tim_giong(kho, du_an, van_hoi, chi_trong=None, bo_qua=None, moc_gio=None):
    """Ảnh giống / cùng khoảnh khắc. van_hoi: dấu vân ảnh đưa vào. moc_gio: giờ chụp của tấm đang xem (nếu có).
    - giống rõ (>= NGUONG_GIONG) luôn lấy;
    - có mốc giờ (tấm đang xem, hoặc tấm trùng >= NGUONG_TRUNG) -> lấy thêm ảnh chụp trong ±CUNG_LUC_GIAY.
    chi_trong: chỉ xét các id này (khách mời chỉ xem ảnh có mặt mình). Trả [(id ảnh, điểm)] giống nhất trước."""
    q = _vec_van(van_hoi)
    diem = []
    for a in kho.nhieu("SELECT id, van, chup_luc FROM anh WHERE du_an=?", du_an):
        if (chi_trong is not None and a["id"] not in chi_trong) or a["id"] == bo_qua:
            continue
        van = a["van"]
        if not van:                                       # ảnh nhập trước khi có dấu vân: tính bù, lưu lại
            van = van_tep(kho, kho.phien_ban(a["id"], 0)["tep_nho"])
            kho.dat_van(a["id"], van)
        diem.append((a["id"], sum(x * y for x, y in zip(q, _vec_van(van))), a["chup_luc"]))
    if moc_gio is None:
        trung = max((x for x in diem if x[1] >= NGUONG_TRUNG), key=lambda x: x[1], default=None)
        moc_gio = trung[2] if trung else None
    kq = [(i, round(s, 3)) for i, s, t in diem
          if s >= NGUONG_GIONG or (moc_gio is not None and t is not None and abs(t - moc_gio) <= CUNG_LUC_GIAY)]
    return sorted(kq, key=lambda x: -x[1])[:GIONG_TOI_DA]


def may_anh(im):
    try:
        return str(im.getexif().get(0x0110) or "").strip()[:60]
    except Exception:
        return ""


def _luu_ban(im, dich_xem, dich_nho):
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    os.makedirs(os.path.dirname(dich_xem), exist_ok=True)
    xem = im.copy()
    xem.thumbnail((CANH_XEM, CANH_XEM), Image.LANCZOS)
    xem.save(dich_xem + ".tam", "JPEG", quality=88, optimize=True, progressive=True)
    os.replace(dich_xem + ".tam", dich_xem)
    nho = xem.copy()
    nho.thumbnail((CANH_NHO, CANH_NHO), Image.LANCZOS)
    nho.save(dich_nho + ".tam", "JPEG", quality=80, optimize=True)
    os.replace(dich_nho + ".tam", dich_nho)
    return xem.size


def _sap_xep(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def liet_ke(thu_muc):
    ds = []
    for goc, con, tep in os.walk(thu_muc):
        con[:] = sorted((c for c in con if not c.startswith(".")), key=_sap_xep)
        for t in tep:
            if not t.startswith(".") and t.lower().endswith(DUOI):     # bỏ cả tệp "._" của macOS
                ds.append(os.path.relpath(os.path.join(goc, t), thu_muc).replace(os.sep, "/"))
    return sorted(ds, key=_sap_xep)


def nhap(kho, du_an):
    """Nhập (hoặc quét lại) thư mục ảnh của dự án. Ảnh đã có (cùng nội dung) thì bỏ qua."""
    d = kho.du_an(du_an)
    tt = VIEC[du_an]
    thu_muc = kho.thu_muc_anh(d)                 # ổ đổi máy (Windows <-> Mac) vẫn tìm ra
    if not os.path.isdir(thu_muc):
        tt.update(dang=False, loi=["Không thấy thư mục ảnh (ổ chưa cắm hoặc đã chuyển): " + thu_muc])
        return
    ds = liet_ke(thu_muc)
    co = kho.da_co_bam(du_an)
    thu_tu = kho.mot("SELECT COALESCE(MAX(thu_tu), 0) AS n FROM anh WHERE du_an=?", du_an)["n"]
    tt.update(tong=len(ds), xong=0, moi=0)
    for rel in ds:
        p = os.path.join(thu_muc, *rel.split("/"))
        try:
            bam = bam_tep(p)
            if bam not in co:
                ma = bam[:10]
                with Image.open(p) as im:
                    chup, may = gio_chup(im), may_anh(im)
                    rong, cao = _luu_ban(im, kho.duong("da%d/%s/v0_xem.jpg" % (du_an, ma)),
                                         kho.duong("da%d/%s/v0_nho.jpg" % (du_an, ma)))
                with Image.open(kho.duong("da%d/%s/v0_nho.jpg" % (du_an, ma))) as nho:
                    van = van_anh(nho)
                thu_tu += 1
                if kho.them_anh(du_an, ma, os.path.basename(rel), rel, bam, chup, thu_tu,
                                {"tep_xem": "da%d/%s/v0_xem.jpg" % (du_an, ma),
                                 "tep_nho": "da%d/%s/v0_nho.jpg" % (du_an, ma), "rong": rong, "cao": cao},
                                van=van, may_anh=may):
                    tt["moi"] += 1
                co.add(bam)
        except Exception as e:                    # một ảnh hỏng không làm dừng cả đợt
            tt["loi"].append("%s: %s" % (rel, str(e)[:120]))
        tt["xong"] += 1
    tt.update(dang=False, xong_luc=time.time())


def bat_dau_nhap(kho, du_an):
    """Chạy nhập ở luồng riêng; mỗi dự án chỉ một đợt nhập cùng lúc."""
    with _KHOA_VIEC:
        if VIEC.get(du_an, {}).get("dang"):
            return False
        VIEC[du_an] = {"dang": True, "tong": 0, "xong": 0, "moi": 0, "loi": [], "bat_dau": time.time()}

    def chay():
        try:
            nhap(kho, du_an)
        except Exception as e:
            VIEC[du_an].update(dang=False, loi=VIEC[du_an]["loi"] + ["Lỗi: %s" % str(e)[:200]])

    threading.Thread(target=chay, daemon=True).start()
    return True


def nhan_ban_sua(kho, yc, du_lieu):
    """Chủ studio tải lên bản đã sửa (xuất từ Loop): đăng luôn thành phiên bản mới của ảnh."""
    ban = _luu_tai_len(kho, yc, du_lieu)
    kho.dang_ban_sua(yc["id"], ban)
    return ban["so"]


def nhan_ban_nhap(kho, yc, du_lieu, ghi, dat_tu_kiem):
    """Máy sửa nộp bản nháp: lưu như bản sửa nhưng khách chưa thấy (trừ loại tự gửi + tự kiểm đạt)."""
    ban = _luu_tai_len(kho, yc, du_lieu)
    return ban["so"], kho.nop_ban_nhap(yc["id"], ban, ghi, dat_tu_kiem)


def van_tep(kho, tep_nho):
    with Image.open(kho.duong(tep_nho)) as im:
        return van_anh(im)


def _luu_tai_len(kho, yc, du_lieu):
    """Giữ nguyên tệp tải lên làm bản đầy đủ, tạo ảnh xem + ảnh nhỏ. Trả dict phiên bản (chưa ghi vào kho)."""
    if not du_lieu or len(du_lieu) > TOI_DA_TAI_LEN:
        raise ValueError("Tệp rỗng hoặc lớn quá (tối đa 80 MB).")
    try:
        with Image.open(io.BytesIO(du_lieu)) as im:
            im.verify()
        im = Image.open(io.BytesIO(du_lieu))
        dang = im.format
    except Exception:
        raise ValueError("Không đọc được ảnh. Dùng JPG hoặc PNG nhé.")
    if dang not in ("JPEG", "PNG"):
        raise ValueError("Chỉ nhận JPG hoặc PNG.")
    so = kho.so_ban_tiep(yc["anh"])
    goc = "da%d/%s/v%d_goc.%s" % (yc["du_an"], yc["ma_anh"], so, "jpg" if dang == "JPEG" else "png")
    xem = "da%d/%s/v%d_xem.jpg" % (yc["du_an"], yc["ma_anh"], so)
    nho = "da%d/%s/v%d_nho.jpg" % (yc["du_an"], yc["ma_anh"], so)
    os.makedirs(os.path.dirname(kho.duong(goc)), exist_ok=True)
    with open(kho.duong(goc) + ".tam", "wb") as f:
        f.write(du_lieu)
    os.replace(kho.duong(goc) + ".tam", kho.duong(goc))
    with im:
        rong, cao = _luu_ban(im, kho.duong(xem), kho.duong(nho))
    return {"so": so, "tep_xem": xem, "tep_nho": nho, "tep_goc": goc, "rong": rong, "cao": cao}
