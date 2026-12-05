#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""THỬ MÁY SỬA trên máy KHÔNG có Loop (Windows / Mac): quy đổi, ghép ảnh, và cả vòng nối với trang
(máy chủ thật + dữ liệu Loop GIẢ + dựng bằng Pillow). Phần gọi Loop thật (dung.py) chỉ thử được trên Mac.
  python3 thu_may.py"""
import hashlib
import io
import json
import math
import os
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

GOC = os.path.dirname(os.path.abspath(__file__))
TRANG = os.path.join(os.path.dirname(GOC), "TRANG")
sys.path.insert(0, GOC)
sys.path.insert(0, TRANG)
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter     # noqa: E402

import ghep       # noqa: E402
import quy_doi    # noqa: E402

KQ = []


def kiem(ten, dk, them=""):
    KQ.append((ten, bool(dk)))
    print(("ĐẠT   " if dk else "HỎNG  ") + ten + (("  -> " + str(them)) if not dk and them != "" else ""), flush=True)


def anh_ngau_nhien(hat, rong=1800, cao=1200):
    """Ảnh có cấu trúc (hình khối, đường) để dấu vân phân biệt được."""
    r = random.Random(hat)
    im = Image.new("RGB", (rong, cao), tuple(r.randrange(40, 200) for _ in range(3)))
    d = ImageDraw.Draw(im)
    for _ in range(40):
        x, y = r.randrange(rong), r.randrange(cao)
        w, h = r.randrange(80, 600), r.randrange(80, 600)
        mau = tuple(r.randrange(256) for _ in range(3))
        (d.ellipse if r.random() < .5 else d.rectangle)([x, y, x + w, y + h], fill=mau)
    return im.filter(ImageFilter.GaussianBlur(3))


def ap_cat_xoay(im, ts):
    """Làm giống Loop: ảnh gốc -> xoay / phóng (để có 'ảnh giao' đúng khung)."""
    W, H = im.size
    M = quy_doi.ma_tran_cat_xoay(ts, W, H)
    if not M:
        return im
    a, b, c = M[0]
    d, e, f = M[1]
    det = a * e - b * d
    inv = (e / det, -b / det, (b * f - e * c) / det, -d / det, a / det, (d * c - a * f) / det)
    return im.transform((W, H), Image.AFFINE, inv, resample=Image.BICUBIC)


def chinh_mau(im):
    """Giả 'đã chỉnh màu' kiểu studio: sáng hơn, tương phản, ấm."""
    im = ImageEnhance.Brightness(im).enhance(1.25)
    im = ImageEnhance.Contrast(im).enhance(1.2)
    r, g, b = im.split()
    return Image.merge("RGB", (r.point(lambda v: min(255, v + 18)), g, b.point(lambda v: max(0, v - 12))))


def tao_loop_gia(goc, anh):
    """Dữ liệu Loop giả: du_an/<pid>/phien/<khoa>.json + anh_nho/<khoa>.jpg. anh = [(tên RAW, ảnh, ts)]."""
    os.makedirs(os.path.join(goc, "anh_nho"))
    os.makedirs(os.path.join(goc, "du_an", "p1", "phien"))
    os.makedirs(os.path.join(goc, "RAW"))
    for ten, im, ts in anh:
        raw = os.path.join(goc, "RAW", ten)
        im.save(raw, "JPEG", quality=95)                 # "RAW" giả (Pillow đọc được)
        khoa = hashlib.sha1(raw.encode()).hexdigest()[:20]
        nho = im.copy()
        nho.thumbnail((360, 360))
        nho.save(os.path.join(goc, "anh_nho", khoa + ".jpg"), "JPEG", quality=85)
        with open(os.path.join(goc, "du_an", "p1", "phien", khoa + ".json"), "w", encoding="utf-8") as f:
            json.dump({"duong": raw, "ts": ts, "luc": "2026-12-04 10:00:00"}, f)


def thu_quy_doi():
    for ts in ({"xoay": 4, "phong": 115, "dich_ngang": 30, "dich_doc": -20}, {"xoay": -7.5, "phong": 100}):
        M = quy_doi.ma_tran_cat_xoay(ts, 3000, 2000)
        loi = 0
        for x, y in ((100, 200), (1500, 1000), (2900, 1900)):
            ox = M[0][0] * x + M[0][1] * y + M[0][2]
            oy = M[1][0] * x + M[1][1] * y + M[1][2]
            nx, ny = quy_doi.nguoc(M, ox, oy)
            loi = max(loi, math.hypot(nx - x, ny - y))
        kiem("affine xoay/phóng: đi rồi về đúng điểm (%s)" % ts, loi < 1e-6, loi)
    kiem("không xoay không phóng: giữ nguyên khung", quy_doi.ma_tran_cat_xoay({"xoay": 0, "phong": 100}, 3000, 2000) is None)
    kh = quy_doi.ke_hoach({}, ["sang_hon", "min_da"], [], 1, 3000, 2000)
    kiem("kế hoạch: chỉ bước đổi, chưa đoán giá trị", kh["buoc"] == {"phoi_sang": 0.3, "dm_min": 25} and kh["xoa"] == [], kh)
    moi, ghi = quy_doi.ap({"phoi_sang": 4.9}, kh, lambda k: {"phoi_sang": 4.9, "dm_min": 30}[k])
    kiem("áp lên giá trị thật của Loop + kẹp giới hạn", moi["phoi_sang"] == 5 and moi["dm_min"] == 55 and ghi["phoi_sang"] == [4.9, 5], ghi)
    kh = quy_doi.ke_hoach({}, ["am_hon"], [], 0.5, 3000, 2000)
    kiem("dựng lại nhẹ hơn: bước × 0,5", kh["buoc"]["nhiet_do_k"] == 250, kh)
    for nut, ly in ((["xoay_thang"], "xoay"), (["khac"], "tự do"), (["xoa_vat"], "vùng")):
        try:
            quy_doi.ke_hoach({}, nut, [], 1, 3000, 2000)
            kiem("việc máy không làm -> làm tay: %s" % nut, False)
        except quy_doi.CanTay as e:
            kiem("việc máy không làm -> làm tay: %s" % nut, ly in str(e), e)
    kh = quy_doi.ke_hoach({"xoay": 0, "phong": 100}, ["xoa_vat"], [[0.1, 0.2, 0.2, 0.1]], 1, 3000, 2000)
    x = kh["xoa"][0]
    kiem("xoá vật, ảnh không xoay: tâm + bán kính đúng", abs(x["d"][0][0] - 0.2) < 1e-3 and abs(x["d"][0][1] - 0.25) < 1e-3
         and abs(x["r"] - 0.1) < 1e-3, x)
    ts = {"xoay": 3, "phong": 120}
    kh = quy_doi.ke_hoach(ts, ["xoa_vat"], [[0.45, 0.45, 0.1, 0.1]], 1, 3000, 2000)
    cx, cy = kh["xoa"][0]["d"][0]
    kiem("xoá vật, ảnh đã phóng 120%: vùng giữa vẫn ở giữa, nhỏ lại", abs(cx - .5) < .01 and abs(cy - .5) < .01
         and kh["xoa"][0]["r"] < 0.05, kh)
    try:
        quy_doi.ke_hoach({"cat_w": 0.6, "cat_h": 0.6}, ["xoa_vat"], [[.1, .1, .1, .1]], 1, 3000, 2000)
        kiem("ảnh có khung cắt riêng: không đoán vùng xoá", False)
    except quy_doi.CanTay:
        kiem("ảnh có khung cắt riêng: không đoán vùng xoá", True)


def thu_ghep(loop):
    cm = ghep.ChiMuc(loop)
    kiem("đọc phiên chỉnh của Loop", cm.nap() == 4, len(cm.ds))
    van = lambda im: __import__("base64").b64encode(im.convert("L").resize((32, 32), Image.BOX).tobytes()).decode()
    A, B, D = anh_ngau_nhien(1), anh_ngau_nhien(2), anh_ngau_nhien(4)
    giao_A = chinh_mau(A)
    giao_A.thumbnail((480, 480))
    u, cach, _ = cm.tim("P1410228_loop.jpg", van(giao_A))
    kiem("ghép theo TÊN (ảnh xuất từ Loop)", cach == "ten" and u["ten"] == "p1410228", (cach, u["ten"]))
    giao_B = chinh_mau(B)
    giao_B.thumbnail((480, 480))
    u, cach, d = cm.tim("001.jpg", van(giao_B))
    kiem("ghép theo NỘI DUNG (Sắp Xếp Hình đổi tên, mất EXIF, đã chỉnh màu)", cach == "noi_dung" and u["ten"] == "p1410300", (cach, u["ten"], d))
    giao_D = chinh_mau(ap_cat_xoay(D, {"xoay": 6, "phong": 125, "dich_ngang": 40}))
    giao_D.thumbnail((480, 480))
    u, cach, d = cm.tim("045.jpg", van(giao_D))
    kiem("ghép theo nội dung khi Loop đã xoay 6° + phóng 125%", cach == "noi_dung" and u["ten"] == "p1410400", (cach, u["ten"], d))
    C = anh_ngau_nhien(99)
    C.thumbnail((480, 480))
    try:
        cm.tim("999.jpg", van(C))
        kiem("ảnh không có trong Loop: không đoán bừa", False)
    except quy_doi.CanTay as e:
        kiem("ảnh không có trong Loop: không đoán bừa", "không chắc" in str(e), e)
    try:
        cm.tim("P1410228.jpg", van(C))           # trùng tên nhưng khác nội dung
        kiem("trùng tên mà khác ảnh: không nhận nhầm", False)
    except quy_doi.CanTay:
        kiem("trùng tên mà khác ảnh: không nhận nhầm", True)


def thu_vong(tam, loop):
    """Máy chủ thật + máy sửa (LoopGia) nói chuyện qua HTTP."""
    import kho as K
    du_lieu, nguon = os.path.join(tam, "DU_LIEU"), os.path.join(tam, "GIAO")
    os.makedirs(nguon)
    giao = [("P1410228.jpg", anh_ngau_nhien(1)), ("001.jpg", anh_ngau_nhien(2)), ("777.jpg", anh_ngau_nhien(77))]
    for ten, im in giao:
        chinh_mau(im).save(os.path.join(nguon, ten), "JPEG", quality=90)
    kho = K.Kho(du_lieu)
    kho.dat_cai_dat("mat_khau_qt", K.bam_mat_khau("mat-khau-thu"))
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    cong = s.getsockname()[1]
    s.close()
    p = subprocess.Popen([sys.executable, os.path.join(TRANG, "may_chu.py"), "--nghe", "127.0.0.1", "--cong", str(cong),
                          "--du-lieu", du_lieu], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    goc = "http://127.0.0.1:%d" % cong
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(goc + "/quan-ly", timeout=1)
                break
            except Exception:
                time.sleep(0.1)
        ck = {}

        def qt(duong, than=None):
            h = {"X-TK": "1", "Content-Type": "application/json", "Cookie": "; ".join("%s=%s" % x for x in ck.items())}
            r = urllib.request.urlopen(urllib.request.Request(goc + duong, None if than is None else json.dumps(than).encode(),
                                                              h, method="GET" if than is None else "POST"))
            for c in r.headers.get_all("Set-Cookie") or []:
                k, v = c.split(";")[0].split("=", 1)
                ck[k] = v
            return json.loads(r.read())
        qt("/api/qt/vao", {"mat_khau": "mat-khau-thu"})
        da = qt("/api/qt/du-an", {"co_dau": "A", "chu_re": "B", "thu_muc": nguon})["id"]
        for _ in range(100):
            if (qt("/api/qt/du-an/%d" % da)["nhap"] or {}).get("dang") is False:
                break
            time.sleep(0.1)
        khoa = qt("/api/qt/khoa-may", {})["khoa"]
        anh = {a["ten_goc"]: a for a in kho.nhieu("SELECT * FROM anh WHERE du_an=?", da)}
        p_cd = kho.tao_phien("cdcr", da, kho.tao_nguoi(da, "cdcr"))
        ma_c = kho.du_an(da)["ma_cdcr"]

        def yc(ten, nut, vung=()):
            r = urllib.request.urlopen(urllib.request.Request(
                goc + "/api/yeu-cau", json.dumps({"ma": ma_c, "anh": anh[ten]["id"], "nut": nut, "vung": list(vung), "ghi_chu": ""}).encode(),
                {"X-TK": "1", "Content-Type": "application/json", "Cookie": "tk%d=%s" % (da, p_cd)}, method="POST"))
            return json.loads(r.read())["id"]

        os.environ["TK_LOOP_GIA"] = loop
        import may_sua
        may_sua.DL = os.path.join(tam, "may_du_lieu")
        may_sua.NK = os.path.join(tam, "may_sua.log")
        trang = may_sua.Trang(goc, khoa)
        may = may_sua.MaySua(trang, may_sua.LoopGia())
        y1 = yc("P1410228.jpg", ["sang_hon"])
        kiem("vòng: máy nhận việc, ghép theo tên, nộp bản nháp", may.lam(trang.nhan()) == "cho_duyet", kho.yeu_cau(y1)["cho_ly_do"])
        y = kho.yeu_cau(y1)
        g = json.loads(y["may_ghi"])
        kiem("vòng: studio thấy thông số đã đổi + tự kiểm + ảnh gốc", g["thong_so"]["phoi_sang"] == [0, 0.3] and g["tu_kiem"]["dat"]
             and g["anh_goc"] == "P1410228.RW2" and g["ghep"] == "ten", g)
        b = kho.phien_ban(y["anh"], y["ban_nhap"])
        with Image.open(kho.duong(b["tep_xem"])) as nhap, Image.open(os.path.join(loop, "RAW", "P1410228.RW2")) as goc_raw:
            sang = sum(nhap.convert("L").resize((64, 64)).getdata()) > sum(goc_raw.convert("L").resize((64, 64)).getdata())
        kiem("vòng: bản nháp dựng từ ảnh GỐC và sáng hơn ảnh gốc", sang)
        y2 = yc("001.jpg", ["am_hon"])
        kiem("vòng: ảnh đổi tên -> ghép theo nội dung", may.lam(trang.nhan()) == "cho_duyet" and
             json.loads(kho.yeu_cau(y2)["may_ghi"])["ghep"] == "noi_dung", kho.yeu_cau(y2)["may_ghi"][:200])
        y3 = yc("777.jpg", ["sang_hon"])
        kiem("vòng: ảnh không có trong Loop -> studio làm tay", may.lam(trang.nhan()) == "lam_tay" and kho.yeu_cau(y3)["ep_tay"] == 1,
             kho.yeu_cau(y3)["cho_ly_do"])
        qt("/api/qt/yeu-cau/%d/dung_lai" % y1, {"he_so": 1.5})
        tep_raw = os.path.join(loop, "RAW", "P1410228.RW2")
        os.rename(tep_raw, tep_raw + ".an")
        kiem("vòng: ảnh RAW vắng (ổ chưa cắm) -> CHỜ, không bỏ việc", may.lam(trang.nhan()) == "cho" and
             "ổ chưa cắm" in kho.yeu_cau(y1)["cho_ly_do"], kho.yeu_cau(y1)["cho_ly_do"])
        os.rename(tep_raw + ".an", tep_raw)
        with kho.ghi() as c:
            c.execute("UPDATE yeu_cau SET cho_den=0 WHERE id=?", (y1,))
        kiem("vòng: cắm lại ổ -> dựng lại mạnh hơn (×1,5)", may.lam(trang.nhan()) == "cho_duyet" and
             json.loads(kho.yeu_cau(y1)["may_ghi"])["thong_so"]["phoi_sang"] == [0, 0.45], kho.yeu_cau(y1)["may_ghi"][:120])
        qt("/api/qt/yeu-cau/%d/duyet" % y1, {})
        kiem("vòng: studio duyệt -> khách thấy", kho.yeu_cau(y1)["trang_thai"] == "da_dang")
        urllib.request.urlopen(urllib.request.Request(goc + "/api/yeu-cau/%d/ung" % y1, json.dumps({"ma": ma_c}).encode(),
                               {"X-TK": "1", "Content-Type": "application/json", "Cookie": "tk%d=%s" % (da, p_cd)}, method="POST"))
        y4 = yc("P1410228.jpg", ["sang_hon"])
        v = trang.nhan()
        kiem("vòng: sửa tiếp trên bản máy đã dựng -> máy nhớ thông số bản trước", v["nguon_ban_goc"] == "may" and
             may.lam(v) == "cho_duyet" and json.loads(kho.yeu_cau(y4)["may_ghi"])["thong_so"]["phoi_sang"] == [0.45, 0.75],
             kho.yeu_cau(y4)["may_ghi"][:160])
        log_mn = open(may_sua.NK, encoding="utf-8").read()
        kiem("nhật ký máy sửa không ghi lời khách / khoá", khoa not in log_mn)
        thu_gop_y_loop(kho, trang, may, loop, (y1, y2, y3, y4))
    finally:
        p.terminate()
        out = p.communicate(timeout=5)[0].decode("utf-8", "replace")
        kiem("máy chủ không có lỗi ngầm", "Traceback" not in out, out[-600:])


def thu_gop_y_loop(kho, trang, may, loop, ycs):
    """Yêu cầu trên trang -> tự ghi vào "Góp ý khách" của Loop (gop_y_khach.json của dự án)."""
    import gop_y_loop
    y1, y2, y3, y4 = ycs
    tep = os.path.join(loop, "du_an", "p1", "gop_y_khach.json")
    cu = {"id": "cu1", "luc": "01/12/2026 10:00", "nut": ["toi_hon"], "muc": "nhe", "nguoi": "studio",
          "ghi_chu": "góp ý có sẵn", "trang_thai": "da_ap", "ap": {"phoi_sang": -0.15}}
    with open(tep, "w", encoding="utf-8") as h:
        json.dump({"phien_ban": 1, "anh": {"p1410500": [cu]}}, h)
    kiem("góp ý: trang liệt kê đủ yêu cầu chưa gửi Loop", sorted(y["id"] for y in trang.gop_y()) == sorted(ycs))
    kiem("góp ý: máy ghi 3 yêu cầu ghép được vào Loop", may.gui_loop() == 3)
    with open(tep, encoding="utf-8") as h:
        d = json.load(h)["anh"]
    a = {y["id"]: y for y in d.get("p1410228", [])}
    kiem("góp ý: đúng ảnh RAW, đúng nút, người gửi, trạng thái Chờ sửa",
         a.get("web-%d" % y1, {}).get("nut") == ["sang_hon"] and a["web-%d" % y1]["nguoi"] == "co_dau_chu_re"
         and a["web-%d" % y1]["trang_thai"] == "cho" and "web-%d" % y4 in a, d)
    kiem("góp ý: ảnh đổi tên (ghép nội dung) -> đổi mã nút sang của Loop (am_hon)",
         [y["nut"] for y in d.get("p1410300", [])] == [["am_hon"]], d.get("p1410300"))
    kiem("góp ý: giữ nguyên góp ý có sẵn trong Loop", d.get("p1410500") == [cu], d.get("p1410500"))
    kiem("góp ý: ảnh không có trong Loop -> không ghi, còn chờ trên trang",
         [y["id"] for y in trang.gop_y()] == [y3] and kho.yeu_cau(y3)["loop_gui"] is None)
    kiem("góp ý: chạy lại không ghi nữa (đã gửi / đang hoãn)", may.gui_loop() == 0)
    kiem("góp ý: ghi lại cùng yêu cầu -> không nhân đôi",
         gop_y_loop.ghi(loop, "p1", "P1410228.RW2", {"id": y1, "nut": ["sang_hon"]}) is False)
    kiem("góp ý: quy đổi đủ mọi nút của trang", set(gop_y_loop.MA_LOOP) == set(m for m, _, _ in __import__("kho").NUT))
    kiem("góp ý: dựng lại nhẹ/mạnh -> mức Loop", gop_y_loop.yeu_cau_loop({"id": 1, "nut": ["am_hon"], "he_so": 0.6})["muc"] == "nhe"
         and gop_y_loop.yeu_cau_loop({"id": 1, "nut": ["am_hon"], "he_so": 1.5})["muc"] == "manh")
    with open(tep, "w", encoding="utf-8") as h:
        h.write("{hỏng")
    try:
        gop_y_loop.ghi(loop, "p1", "P1410228.RW2", {"id": 999, "nut": ["sang_hon"]})
        kiem("góp ý: tệp Loop hỏng -> không ghi đè", False)
    except ValueError:
        kiem("góp ý: tệp Loop hỏng -> không ghi đè", open(tep, encoding="utf-8").read() == "{hỏng")
    try:                                          # Loop thật (nếu có trên máy): đọc được tệp máy ghi không
        import duong_dan
        sys.dont_write_bytecode = True            # không để __pycache__ vào thư mục Loop
        sys.path.insert(0, os.path.join(duong_dan.lay("loop_retouch"), "loop_retouch"))
        import gop_y_khach as gyk
    except Exception:
        return
    with open(tep, "w", encoding="utf-8") as h:
        json.dump({"phien_ban": 1, "anh": d}, h)
    ds = gyk.doc(os.path.dirname(tep))["anh"].get("p1410228", [])
    kiem("góp ý: Loop thật đọc được, nút đều có trong danh mục Loop",
         len(ds) == 2 and all(gyk._sach(y)["nut"] == y["nut"] for y in ds)
         and set(gop_y_loop.MA_LOOP.values()) <= set(gyk.THEO_MA), ds)


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    tam = tempfile.mkdtemp(prefix="thu_may_")
    try:
        thu_quy_doi()
        loop = os.path.join(tam, "LOOP")
        tao_loop_gia(loop, [("P1410228.RW2", anh_ngau_nhien(1), {"phoi_sang": 0}),
                            ("P1410300.RW2", anh_ngau_nhien(2), {}),
                            ("P1410400.RW2", anh_ngau_nhien(4), {"xoay": 6, "phong": 125, "dich_ngang": 40}),
                            ("P1410500.RW2", anh_ngau_nhien(5), {})])
        thu_ghep(loop)
        thu_vong(tam, loop)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    hong = [t for t, ok in KQ if not ok]
    print("\n%d / %d mục ĐẠT" % (len(KQ) - len(hong), len(KQ)))
    return 1 if hong else 0


if __name__ == "__main__":
    sys.exit(main())
