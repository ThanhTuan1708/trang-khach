# -*- coding: utf-8 -*-
"""GHÉP ảnh giao (trên trang) <-> ảnh RAW + phiên chỉnh trong Loop Retouch. CHỈ ĐỌC dữ liệu Loop.

Loop lưu: <DU_LIEU>/du_an/<pid>/phien/<khoa>.json = {"duong": RAW, "ts": thông số}
          <DU_LIEU>/anh_nho/<khoa>.jpg = ảnh nhỏ 360 px của ảnh GỐC (chưa chỉnh).
Thứ tự ghép (dừng ở bước đầu tiên chắc chắn):
  1. TÊN: ảnh giao xuất từ Loop mang tên RAW (P1410228.jpg, P1410228_loop.jpg) -> so tên, rồi kiểm nội dung.
  2. NỘI DUNG: ảnh đã qua Sắp Xếp Hình (đổi tên, mất EXIF) -> so dấu vân 32x32 xám với ảnh nhỏ gốc của Loop
     (đã áp xoay / phóng như phiên chỉnh). Giống nhất phải đủ cao VÀ bỏ xa ảnh thứ hai, không thì không đoán.
Bảng ghép lưu ở du_lieu/ghep.json (có đường dẫn ảnh khách: CHỈ để trên máy Mac này)."""
import base64
import glob
import json
import math
import os
import re

from PIL import Image

import quy_doi

NGUONG_TEN = 0.55        # cùng tên: nội dung chỉ cần giống vừa phải (màu đã chỉnh khác nhiều)
NGUONG_ND = 0.80         # chỉ so nội dung: phải giống rõ
CACH_ND = 0.06           # và hơn ảnh thứ hai ít nhất chừng này


def goc_ten(ten):
    """'P1410228_loop (2).jpg' -> 'p1410228'"""
    t = os.path.splitext(os.path.basename(ten))[0].lower()
    t = re.sub(r"\s*\(\d+\)$", "", t)
    return re.sub(r"_(loop|in)$", "", t)


def van_tu_anh(im):
    return list(im.convert("L").resize((32, 32), Image.BOX).tobytes())


def van_tu_chuoi(s):
    return list(base64.b64decode(s))


def giong(a, b):
    """Tương quan (đã trừ trung bình, chia độ lệch): 1 = cùng cấu trúc, bất kể sáng / màu đổi đều."""
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    da, db = [x - ma for x in a], [x - mb for x in b]
    sa, sb = math.sqrt(sum(x * x for x in da)), math.sqrt(sum(x * x for x in db))
    if not sa or not sb:
        return 0.0
    return sum(x * y for x, y in zip(da, db)) / (sa * sb)


def van_ung_vien(tep_nho, ts):
    """Ảnh nhỏ gốc của Loop -> áp xoay / phóng như phiên chỉnh -> dấu vân."""
    with Image.open(tep_nho) as im:
        im = im.convert("L")
        W, H = im.size
        M = quy_doi.ma_tran_cat_xoay(ts, W, H)
        if M:
            # Pillow cần ma trận RA -> VÀO (nghịch đảo của M)
            a, b, c = M[0]
            d, e, f = M[1]
            det = a * e - b * d
            inv = (e / det, -b / det, (b * f - e * c) / det, -d / det, a / det, (d * c - a * f) / det)
            im = im.transform((W, H), Image.AFFINE, inv, resample=Image.BILINEAR)
        return van_tu_anh(im)


class ChiMuc:
    def __init__(self, du_lieu_loop, tep_luu=None):
        self.goc = du_lieu_loop
        self.tep_luu = tep_luu
        self.ds = []                 # [{"duong", "ts", "khoa", "ten"}]
        self._van = {}               # khoa -> dấu vân (tính khi cần)

    def nap(self):
        """Đọc mọi phiên chỉnh của mọi dự án Loop (chỉ đọc JSON)."""
        self.ds = []
        for f in glob.glob(os.path.join(glob.escape(self.goc), "du_an", "*", "phien", "*.json")):
            try:
                with open(f, encoding="utf-8") as h:
                    j = json.load(h)
            except (OSError, ValueError):
                continue
            if isinstance(j, dict) and isinstance(j.get("ts"), dict) and j.get("duong"):
                self.ds.append({"duong": j["duong"], "ts": j["ts"], "khoa": os.path.splitext(os.path.basename(f))[0],
                                "ten": goc_ten(j["duong"]), "luc": j.get("luc", ""),
                                "du_an": os.path.basename(os.path.dirname(os.path.dirname(f)))})
        return len(self.ds)

    def van(self, u):
        if u["khoa"] not in self._van:
            nho = os.path.join(self.goc, "anh_nho", u["khoa"] + ".jpg")
            self._van[u["khoa"]] = van_ung_vien(nho, u["ts"]) if os.path.exists(nho) else None
        return self._van[u["khoa"]]

    def tim(self, ten_giao, van_giao):
        """Trả (ứng viên, cách ghép, điểm) hoặc raise quy_doi.CanTay khi không chắc."""
        vg = van_tu_chuoi(van_giao) if van_giao else None
        cung_ten = [u for u in self.ds if u["ten"] == goc_ten(ten_giao)]
        if cung_ten:
            if not vg:
                if len(cung_ten) == 1:
                    return cung_ten[0], "ten", None
            else:
                xep = sorted(((giong(vg, self.van(u)), u) for u in cung_ten if self.van(u)), key=lambda x: -x[0])
                if xep and xep[0][0] >= NGUONG_TEN:
                    return xep[0][1], "ten", round(xep[0][0], 3)
        if not vg:
            raise quy_doi.CanTay("không tìm thấy ảnh gốc theo tên, ảnh giao không có dấu vân để so")
        xep = sorted(((giong(vg, self.van(u)), u) for u in self.ds if self.van(u)), key=lambda x: -x[0])
        if not xep:
            raise quy_doi.CanTay("Loop chưa có ảnh nhỏ nào để so")
        d1 = xep[0][0]
        d2 = xep[1][0] if len(xep) > 1 else -1
        if d1 >= NGUONG_ND and d1 - d2 >= CACH_ND:
            return xep[0][1], "noi_dung", round(d1, 3)
        raise quy_doi.CanTay("không chắc ảnh gốc (giống nhất %.2f, thứ hai %.2f)" % (d1, d2))
