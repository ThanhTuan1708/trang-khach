#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""THỬ TÌM ẢNH BẰNG KHUÔN MẶT + TÌM ẢNH GIỐNG với ảnh cưới THẬT (máy chủ thật, dữ liệu tạm).
Cần opencv + numpy + thư mục ảnh mẫu. Ảnh mẫu là ảnh khách: chỉ dùng trên máy studio, kết quả không gửi đi đâu.
  python3 thu_mat.py ["thư mục ảnh mẫu"]     (mặc định: biến TK_ANH_MAU, hoặc ../../../mau hinh)"""
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC)
import kho as K                    # noqa: E402
from PIL import Image              # noqa: E402

KQ = []


def kiem(ten, dk, them=""):
    KQ.append((ten, bool(dk)))
    print(("ĐẠT   " if dk else "HỎNG  ") + ten + (("  -> " + str(them)) if not dk and them != "" else ""), flush=True)


def goi(goc, duong, than=None, ck=None, kieu="application/json"):
    h = {"X-TK": "1"}
    if ck:
        h["Cookie"] = ck
    du = None
    if than is not None:
        du = than if isinstance(than, bytes) else json.dumps(than).encode()
        h["Content-Type"] = "image/jpeg" if isinstance(than, bytes) else kieu
    r = urllib.request.Request(goc + duong, du, h, method="POST" if than is not None else "GET")
    try:
        with urllib.request.urlopen(r, timeout=120) as res:
            return res.status, json.loads(res.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def jpg(p, canh=1600, cat=None):
    with Image.open(p) as im:
        im = im.convert("RGB")
        if cat:
            w, h = im.size
            im = im.crop((int(cat[0] * w), int(cat[1] * h), int(cat[2] * w), int(cat[3] * h)))
        im.thumbnail((canh, canh))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=85)
        return b.getvalue()


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    mau = (sys.argv[1:] or [os.environ.get("TK_ANH_MAU") or os.path.join(GOC, "..", "..", "..", "mau hinh")])[0]
    if not os.path.isdir(mau):
        print("Không có thư mục ảnh mẫu:", mau)
        return 2
    tam = tempfile.mkdtemp(prefix="thu_mat_")
    du_lieu = os.path.join(tam, "DU_LIEU")
    kho = K.Kho(du_lieu)
    kho.dat_cai_dat("mat_khau_qt", K.bam_mat_khau("mat-khau-thu"))
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    cong = s.getsockname()[1]
    s.close()
    p = subprocess.Popen([sys.executable, os.path.join(GOC, "may_chu.py"), "--nghe", "127.0.0.1", "--cong", str(cong),
                          "--du-lieu", du_lieu], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    goc = "http://127.0.0.1:%d" % cong
    try:
        for _ in range(150):
            try:
                urllib.request.urlopen(goc + "/quan-ly", timeout=1)
                break
            except Exception:
                time.sleep(0.2)
        r = urllib.request.urlopen(urllib.request.Request(goc + "/api/qt/vao", b'{"mat_khau":"mat-khau-thu"}',
                                                          {"X-TK": "1", "Content-Type": "application/json"}, method="POST"))
        ckqt = r.headers.get("Set-Cookie").split(";")[0]
        da = goi(goc, "/api/qt/du-an", {"co_dau": "A", "chu_re": "B", "thu_muc": mau}, ckqt)[1]["id"]
        t0 = time.time()
        while time.time() - t0 < 600:
            j = goi(goc, "/api/qt/du-an/%d" % da, ck=ckqt)[1]
            m = j.get("mat") or {}
            if j["nhap"] and not j["nhap"]["dang"] and m.get("tong") == j["thong_ke"]["so_anh"] and m.get("da_quet") == m.get("tong") and not m.get("dang"):
                break
            time.sleep(1)
        kiem("quét mặt xong toàn bộ ảnh (%s ảnh, %s khuôn mặt, %.0f giây)" % (m.get("tong"), m.get("so_mat"), time.time() - t0),
             m.get("tong") and m.get("da_quet") == m.get("tong") and m.get("so_mat", 0) > m["tong"], m)
        kiem("chỉ mục mặt lưu ở DU_LIEU (numpy, không pickle)", os.path.exists(os.path.join(du_lieu, "da%d" % da, "mat.npz")))
        anh = {a["ten_goc"][:-4]: a["id"] for a in kho.nhieu("SELECT id, ten_goc FROM anh WHERE du_an=?", da)}
        d = kho.du_an(da)
        ck_c = "tk%d=%s" % (da, kho.tao_phien("cdcr", da, kho.tao_nguoi(da, "cdcr")))
        ck_k = "tk%d=%s" % (da, kho.tao_phien("khach", da, kho.tao_nguoi(da, "khach")))
        tep_truoc = set()
        for g, _, ts in os.walk(du_lieu):
            tep_truoc |= {os.path.join(g, t) for t in ts}

        # --- tìm theo mặt: "selfie" = khung mặt cô dâu cắt từ một tấm chân dung
        selfie = jpg(os.path.join(mau, "377A9917.jpg"), 1200, cat=(0.25, 0.05, 0.85, 0.55))
        c, j = goi(goc, "/api/tim-anh?ma=%s&kieu=mat" % d["ma_cdcr"], selfie, ck_c)
        ds = j.get("ds") or []
        chan_dung = {"377A9938", "377A9923", "377A9724", "377A9465", "377A9484", "377A9494", "377A9498", "377A9506", "377A9616"}
        trung = {k for k, i in anh.items() if i in {x["anh"] for x in ds}}
        kiem("quét mặt cô dâu: ra nhiều ảnh, có các tấm chân dung cô dâu", c == 200 and j.get("kieu") == "mat" and len(ds) >= 10 and
             len(trung & chan_dung) >= 5, (c, len(ds), sorted(trung & chan_dung), j.get("loi")))
        kiem("kết quả xếp giống nhất trước, có nhãn chắc / có thể", ds == sorted(ds, key=lambda x: -x["s"]) and any(x["chac"] for x in ds))
        # --- ảnh nhiều người cỡ mặt ngang nhau -> hỏi chọn mặt
        c, j = goi(goc, "/api/tim-anh?ma=%s&kieu=tu_dong" % d["ma_cdcr"], jpg(os.path.join(mau, "377A0045.jpg")), ck_c)
        kiem("ảnh nhóm: bắt khách chạm chọn mặt mình", c == 200 and len(j.get("chon_mat") or []) >= 2, j)
        c, j = goi(goc, "/api/tim-anh?ma=%s&kieu=tu_dong&chon=0" % d["ma_cdcr"], jpg(os.path.join(mau, "377A0045.jpg")), ck_c)
        kiem("chọn mặt số 1 -> tìm theo mặt đó", c == 200 and j.get("kieu") == "mat" and len(j.get("ds") or []) >= 3, (c, j.get("kieu"), len(j.get("ds") or [])))
        # --- không có mặt -> tìm ảnh giống: cắt một góc ảnh phù dâu, thu nhỏ, đổi sáng
        with Image.open(os.path.join(mau, "377A0086.jpg")) as im:
            im = im.convert("RGB").resize((900, 600))
            b = io.BytesIO()
            Image.eval(im, lambda v: min(255, int(v * 1.15))).save(b, "JPEG", quality=70)
        c, j = goi(goc, "/api/tim-anh?ma=%s&kieu=giong" % d["ma_cdcr"], b.getvalue(), ck_c)
        kiem("tìm bằng ảnh (chụp lại, đổi sáng): tấm gốc đứng đầu, kèm ảnh cùng khoảnh khắc", c == 200 and j.get("kieu") == "giong" and j["ds"]
             and j["ds"][0]["anh"] == anh["377A0086"] and j["ds"][0]["s"] > 0.9,
             (c, j.get("ds", [])[:3]))
        c, j = goi(goc, "/api/tim-anh?ma=%s&kieu=giong&anh=%d" % (d["ma_cdcr"], anh["377A9917"]), {}, ck_c)
        kiem("ảnh giống một tấm: ra các tấm cùng khoảnh khắc (9938, 9923), không trả lại chính nó", c == 200 and
             {anh["377A9938"], anh["377A9923"]} <= {x["anh"] for x in j["ds"]} and all(x["anh"] != anh["377A9917"] for x in j["ds"]),
             (c, j.get("ds", [])[:3]))
        # --- khách mời 'chỉ xem ảnh có mặt mình'
        kiem("khách mời chưa tìm mặt: chưa thấy ảnh nào", goi(goc, "/api/anh?ma=" + d["ma_khach"], ck=ck_k)[1]["ds"] == [])
        c, j = goi(goc, "/api/tim-anh?ma=%s&kieu=giong" % d["ma_khach"], b.getvalue(), ck_k)
        kiem("khách mời tìm ảnh giống KHÔNG mở được ảnh ngoài phần mình được xem", c == 200 and j["ds"] == [], j.get("ds", [])[:3])
        c, j = goi(goc, "/api/tim-anh?ma=%s&kieu=mat" % d["ma_khach"], selfie, ck_k)
        thay = goi(goc, "/api/anh?ma=" + d["ma_khach"], ck=ck_k)[1]["ds"]
        kiem("khách mời quét mặt -> thấy đúng các ảnh có mình", c == 200 and len(thay) == len(j["ds"]) > 0, (len(thay), len(j.get("ds") or [])))
        # --- dò mặt cho màn quét camera
        c, j = goi(goc, "/api/mat/kiem?ma=" + d["ma_khach"], jpg(os.path.join(mau, "377A9938.jpg"), 480), ck_k)
        kiem("quét camera: dò ra khuôn mặt trong khung nhỏ", c == 200 and len(j.get("mat") or []) >= 1 and j["rong"] <= 480, j)
        kiem("không có phiên thì không quét được", goi(goc, "/api/mat/kiem?ma=" + d["ma_khach"], b"x")[0] == 401)
        tep_sau = set()
        for g, _, ts in os.walk(du_lieu):
            tep_sau |= {os.path.join(g, t) for t in ts}
        moi = {os.path.basename(x) for x in tep_sau - tep_truoc} - {"trang_khach.sqlite3-wal", "trang_khach.sqlite3-shm"}
        kiem("ảnh khách gửi KHÔNG được lưu xuống ổ", not moi, moi)
    finally:
        p.terminate()
        out = p.communicate(timeout=10)[0].decode("utf-8", "replace")
        kiem("máy chủ không có lỗi ngầm", "Traceback" not in out, out[-800:])
        shutil.rmtree(tam, ignore_errors=True)
    hong = [t for t, ok in KQ if not ok]
    print("\n%d / %d mục ĐẠT" % (len(KQ) - len(hong), len(KQ)))
    return 1 if hong else 0


if __name__ == "__main__":
    sys.exit(main())
