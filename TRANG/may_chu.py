#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MÁY CHỦ TRANG KHÁCH (giai đoạn T1: chỉ trong Wi-Fi studio, KHÔNG mở ra Internet).

  python3 may_chu.py                     chạy ở cổng 8100
  python3 may_chu.py --cong 8200         đổi cổng
  python3 may_chu.py --doi-mat-khau      tạo mật khẩu mới cho trang quản lý (in ra màn hình) rồi thoát

  Trang quản lý (chủ studio):  http://<máy>:8100/quan-ly
  Cô dâu chú rể:               http://<máy>:8100/c/<mã>   + PIN 6 số
  Khách mời (mã QR):           http://<máy>:8100/k/<mã>

Dữ liệu: thư mục DU_LIEU cạnh thư mục TRANG (đổi bằng --du-lieu hoặc biến TK_DU_LIEU).
Chỉ dùng thư viện chuẩn + Pillow. Tìm mặt (mat.py) cần thêm opencv + numpy; thiếu thì tự tắt."""
import argparse
import base64
import json
import os
import re
import secrets
import shutil
import socket
import sys
import time
import traceback
import urllib.parse
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC)
import anh as A    # noqa: E402
import kho as K    # noqa: E402
import thanh_toan as T    # noqa: E402

try:
    import mat as M
except Exception:              # thiếu opencv / numpy / mô hình: chạy không có tìm mặt
    M = None

WEB = os.path.join(GOC, "web")
CSP = ("default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'self'; "
       "frame-ancestors 'none'")
# Trang web studio: như CSP chung + cho phép khung bản đồ Google (chỉ trang studio; trang khách vẫn chặn)
CSP_STUDIO = CSP + "; frame-src https://maps.google.com https://www.google.com"
MA = r"([A-Za-z0-9_-]{6,40})"

KHO = None
MAT = None
DIA_CHI = ""
TUYEN = []
SAI = {}       # nhập sai PIN / mật khẩu: khoá -> (số lần, khoá tới lúc)


def tuyen(method, mau):
    def dk(f):
        TUYEN.append((method, re.compile("^" + mau + "$"), f))
        return f
    return dk


def kiem_sai(khoa):
    _, toi = SAI.get(khoa, (0, 0))
    if toi > time.time():
        raise K.Loi("cho", "Sai nhiều lần quá. Thử lại sau %d phút nhé." % ((toi - time.time()) // 60 + 1), 429)


def ghi_sai(khoa):
    n = SAI.get(khoa, (0, 0))[0] + 1
    SAI[khoa] = (0, time.time() + 600) if n >= 5 else (n, 0)


def so(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        raise K.Loi("so", "Số không hợp lệ.")


def khong_co(gi="Không tìm thấy."):
    return K.Loi("khong_co", gi, 404)


def yc_cong_khai(y, p):
    """Yêu cầu sửa gửi cho trang khách: bỏ thông tin nội bộ (đường dẫn ảnh gốc)."""
    kq = {k: y[k] for k in ("id", "anh", "ma_anh", "vai", "nut", "vung", "ghi_chu", "muc", "trang_thai", "loi_nhan",
                            "phien_ban_goc", "phien_ban_moi", "ban_hien", "tao_luc", "cap_nhat")}
    kq["cua_toi"] = y["nguoi"] == p["nguoi"]
    kq["ten_nguoi"] = y["ten_nguoi"] if (p["vai"] == "cdcr" or kq["cua_toi"]) else ""
    return kq


class XuLy(BaseHTTPRequestHandler):
    server_version = "TrangKhach"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *a):          # không ghi nhật ký truy cập: link có chứa mã dự án
        pass

    # ---------- trả lời ----------
    def _dau(self, code, loai, dai, them=()):
        self.send_response(code)
        self.send_header("Content-Type", loai)
        self.send_header("Content-Length", str(dai))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        for k, v in them:
            self.send_header(k, v)
        self.end_headers()

    def json(self, obj, code=200, them=()):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._dau(code, "application/json; charset=utf-8", len(b), [("Cache-Control", "no-store")] + list(them))
        self.wfile.write(b)

    def tep(self, p, loai, cache="no-cache", them=()):
        try:
            dai = os.path.getsize(p)
            f = open(p, "rb")
        except OSError:
            raise khong_co("Không tìm thấy tệp.")
        with f:
            self._dau(200, loai, dai, [("Cache-Control", cache)] + list(them))
            shutil.copyfileobj(f, self.wfile)

    def trang(self, ten):
        self.tep(os.path.join(WEB, ten), "text/html; charset=utf-8", "no-cache", [("Content-Security-Policy", CSP)])

    def gui_anh(self, a, loai, v, cho_nhap=False):
        so_ban = int(v) if v and v.isdigit() else a["phien_ban"]
        b = KHO.phien_ban(a["id"], so_ban)
        if not b or (not b["cong_khai"] and not cho_nhap):      # bản nháp của máy: khách không xem được
            raise khong_co("Không có bản này.")
        them = []
        if loai == "goc":
            if not b["tep_goc"]:
                raise khong_co("Bản này không có tệp đầy đủ (ảnh giao nằm ở thư mục nguồn).")
            p, kieu = KHO.duong(b["tep_goc"]), ("image/png" if b["tep_goc"].endswith(".png") else "image/jpeg")
        else:
            p, kieu = KHO.duong(b["tep_nho"] if loai == "nho" else b["tep_xem"]), "image/jpeg"
        if loai in ("tai", "goc"):
            ten = os.path.splitext(a["ten_goc"])[0] + ("" if so_ban == 0 else "_sua%d" % so_ban) + os.path.splitext(p)[1]
            an_toan = re.sub(r"[^A-Za-z0-9._-]", "_", ten)
            them.append(("Content-Disposition", "attachment; filename=\"%s\"; filename*=UTF-8''%s"
                         % (an_toan, urllib.parse.quote(ten))))
        cache = "private, max-age=604800" if v else "no-cache"    # mỗi bản không bao giờ đổi nội dung
        self.tep(p, kieu, cache, them)

    # ---------- đọc yêu cầu ----------
    def cookie(self, ten):
        c = cookies.SimpleCookie()
        try:
            c.load(self.headers.get("Cookie", ""))
        except cookies.CookieError:
            return None
        return c[ten].value if ten in c else None

    @staticmethod
    def dat_cookie(ten, gia_tri, ngay=30):
        return ("Set-Cookie", "%s=%s; Path=/; Max-Age=%d; HttpOnly; SameSite=Lax" % (ten, gia_tri, int(ngay * 86400)))

    def than(self, toi_da):
        try:
            n = int(self.headers.get("Content-Length"))
        except (TypeError, ValueError):
            raise K.Loi("dai", "Thiếu độ dài nội dung.", 411)
        if n < 0 or n > toi_da:
            raise K.Loi("lon", "Nội dung lớn quá.", 413)
        b = self.rfile.read(n)
        self._da_doc = True
        return b

    def json_vao(self):
        try:
            d = json.loads(self.than(64 * 1024).decode("utf-8") or "{}")
        except (UnicodeDecodeError, ValueError):
            raise K.Loi("json", "Dữ liệu gửi lên không hợp lệ.")
        if not isinstance(d, dict):
            raise K.Loi("json", "Dữ liệu gửi lên không hợp lệ.")
        return d

    def ngu_canh(self, ma, can_vao=True):
        """Mã trong link -> (dự án, loại link 'khach' | 'cdcr', phiên hoặc None)."""
        d, loai = KHO.du_an_theo_ma(ma if isinstance(ma, str) else None)
        if not d:
            raise khong_co("Link không đúng hoặc đã đổi. Bạn hỏi lại studio nhé.")
        p = KHO.phien(self.cookie("tk%d" % d["id"]))
        if p and (p["du_an"] != d["id"] or p["vai"] not in ("khach", "cdcr")):
            p = None
        if p and loai == "cdcr" and p["vai"] != "cdcr":       # link cô dâu chú rể: bắt buộc đã nhập PIN
            p = None
        if can_vao and not p:
            raise K.Loi("can_vao", "Bạn cần vào lại trang.", 401)
        return d, loai, p

    def qt(self):
        # Bật lại mật khẩu 05/12/2026 khi đưa trang ra Internet (bản không mật khẩu: _BAN_CU/truoc_bo_mat_khau_20261204 là bản CÓ).
        p = KHO.phien(self.cookie("tkqt"))
        if not p or p["vai"] != "qt":
            raise K.Loi("can_vao", "Cần đăng nhập trang quản lý.", 401)
        return p

    # ---------- chạy ----------
    def do_GET(self):
        self._chay("GET")

    def do_POST(self):
        self._chay("POST")

    def _chay(self, method):
        self._da_doc = False
        u = urllib.parse.urlsplit(self.path)
        self.q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        try:
            if method == "POST" and self.headers.get("X-TK") != "1":    # chặn trang lạ gửi hộ (CSRF)
                raise K.Loi("xac_nhan", "Thiếu dấu xác nhận.", 403)
            for m, mau, f in TUYEN:
                if m == method:
                    k = mau.match(u.path)
                    if k:
                        f(self, *k.groups())
                        if method == "POST" and not self._da_doc:     # thân chưa đọc: bỏ đi để kết nối giữ mở không lẫn
                            try:
                                n = int(self.headers.get("Content-Length") or 0)
                            except ValueError:
                                n = -1
                            if 0 <= n <= 1024 * 1024:
                                self.rfile.read(n)
                            else:
                                self.close_connection = True
                        return
            raise khong_co("Không có trang này.")
        except K.Loi as e:
            if method == "POST" and not self._da_doc:
                self.close_connection = True                  # chưa đọc thân yêu cầu: đóng kết nối cho sạch
                try:                                          # thân nhỏ: đọc bỏ trước, kẻo Windows cắt kết nối (RST) khi trình duyệt chưa đọc được câu trả lời lỗi
                    n = int(self.headers.get("Content-Length") or 0)
                    if 0 < n <= 64 * 1024:
                        self.rfile.read(n)
                except (ValueError, OSError):
                    pass
            self.json({"loi": e.ma, "loi_nhan": e.loi_nhan}, e.http)
        except ValueError as e:                                 # lỗi kiểm ảnh tải lên
            self.close_connection = True
            self.json({"loi": "gia_tri", "loi_nhan": str(e)}, 400)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception:
            traceback.print_exc()
            self.close_connection = True
            try:
                self.json({"loi": "may_chu", "loi_nhan": "Máy chủ gặp lỗi, bạn thử lại sau nhé."}, 500)
            except Exception:
                pass


# ====================== TRANG ======================
TRANG_CHU = None      # thư mục trang web studio (duong_dan.json: trang_studio); không có thì "/" về trang quản lý
LOAI_TINH = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8",
             ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml",
             ".woff2": "font/woff2", ".ico": "image/x-icon"}


@tuyen("GET", r"/")
def trang_goc(h):
    if TRANG_CHU:
        return h.tep(os.path.join(TRANG_CHU, "index.html"), LOAI_TINH[".html"], "no-cache", [("Content-Security-Policy", CSP_STUDIO)])
    h._dau(302, "text/plain", 0, [("Location", "/quan-ly")])


TRANG_CON = ("gioi-thieu", "album", "dich-vu", "bang-gia", "anh-cuoi", "lien-he")    # mỗi mục menu một trang (như HayDay)


@tuyen("GET", r"/(gioi-thieu|album|dich-vu|bang-gia|anh-cuoi|lien-he)")
def trang_con_thieu_gach(h, slug):
    h._dau(301, "text/plain", 0, [("Location", "/%s/" % slug)])


@tuyen("GET", r"/(gioi-thieu|album|dich-vu|bang-gia|anh-cuoi|lien-he)/")
def trang_con(h, slug):
    if not TRANG_CHU:
        raise khong_co()
    h.tep(os.path.join(TRANG_CHU, slug, "index.html"), LOAI_TINH[".html"], "no-cache", [("Content-Security-Policy", CSP_STUDIO)])


@tuyen("GET", r"/((?:anh|phong)/[A-Za-z0-9._-]+|phong\.css|chung\.(?:css|js))")
def trang_chu_tep(h, ten):
    """Tệp của trang web studio: chỉ trong thư mục trang, chỉ các loại tệp ở LOAI_TINH."""
    kieu = LOAI_TINH.get(os.path.splitext(ten)[1].lower())
    if not TRANG_CHU or not kieu or ".." in ten:
        raise khong_co()
    p = os.path.realpath(os.path.join(TRANG_CHU, *ten.split("/")))
    if os.path.commonpath([p, os.path.realpath(TRANG_CHU)]) != os.path.realpath(TRANG_CHU):
        raise khong_co()
    # CSS / JS đổi khi sửa trang: luôn hỏi lại (trang gắn ?v=<băm>); ảnh, phông: lưu tạm 1 ngày
    h.tep(p, kieu, "no-cache" if kieu.startswith(("text/", "application/")) else "public, max-age=86400")


@tuyen("GET", r"/(?:k|c)/" + MA + r"/?")
def trang_khach(h, ma):
    h.trang("khach.html")


@tuyen("GET", r"/quan-ly/?")
def trang_quan_ly(h):
    h.trang("quan-ly.html")


@tuyen("GET", r"/tinh/(qr\.js|phong\.css|phong/cormorant-[0-9]{3}-(?:normal|italic)-[a-z-]+\.woff2|logo-(?:den|trang|bieu-tuong)\.png)")
def tinh(h, ten):
    kieu = {".js": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
            ".woff2": "font/woff2", ".png": "image/png"}[os.path.splitext(ten)[1]]
    h.tep(os.path.join(WEB, *ten.split("/")), kieu, "public, max-age=2592000" if ten.endswith((".woff2", ".png")) else "no-cache")


# ====================== KHÁCH + CÔ DÂU CHÚ RỂ ======================
@tuyen("GET", r"/api/trang")
def api_trang(h):
    d, loai, p = h.ngu_canh(h.q.get("ma"), can_vao=False)
    kq = {"loai_link": loai, "vai": p["vai"] if p else None,
          "co_dau": d["co_dau"], "chu_re": d["chu_re"], "ngay": d["ngay"], "loi_cam_on": d["loi_cam_on"],
          "thuong_hieu": KHO.lay_cai_dat("thuong_hieu", "Loop Production"), "lien_he": KHO.lay_cai_dat("lien_he", "")}
    kq["can_pin"] = bool(d["can_pin"])
    if p:
        ng = KHO.mot("SELECT ten FROM nguoi WHERE id=?", p["nguoi"]) or {}
        kq.update(cho_cdcr_duyet=bool(d["cho_cdcr_duyet"]), cho_dat_in=bool(d["cho_dat_in"]))
        kq.update(khach_xem=d["khach_xem"], khach_gop_y=bool(d["khach_gop_y"]), so_anh_album=d["so_anh_album"],
                  luot_sua=d["luot_sua"], tim_mat=bool(MAT), ten=ng.get("ten", ""),
                  nut=[{"ma": m, "nhan": n, "muc": c} for m, n, c in K.NUT], nhom=K.NHOM,
                  can_vung=sorted(K.CAN_VUNG), trang_thai=K.TRANG_THAI_KHACH)
    h.json(kq)


@tuyen("POST", r"/api/vao")
def api_vao(h):
    b = h.json_vao()
    d, loai, _ = h.ngu_canh(b.get("ma"), can_vao=False)
    if loai != "cdcr" or not d["can_pin"]:
        raise K.Loi("khong_quyen", "Link này không cần PIN.", 403)
    khoa = "pin%d-%s" % (d["id"], h.client_address[0])
    kiem_sai(khoa)
    pin = str(b.get("pin", "")).strip()
    if not re.fullmatch(r"\d{6}", pin) or not K.dung_mat_khau(pin, d["pin_bam"]):
        ghi_sai(khoa)
        raise K.Loi("sai_pin", "PIN chưa đúng. Bạn xem lại tin nhắn của studio nhé.", 403)
    SAI.pop(khoa, None)
    t = KHO.tao_phien("cdcr", d["id"], KHO.tao_nguoi(d["id"], "cdcr", "Cô dâu chú rể"))
    h.json({"ok": True}, them=[h.dat_cookie("tk%d" % d["id"], t)])


@tuyen("POST", r"/api/khach")
def api_khach(h):
    b = h.json_vao()
    d, loai, p = h.ngu_canh(b.get("ma"), can_vao=False)
    if loai == "cdcr" and d["can_pin"]:
        raise K.Loi("can_pin", "Link này cần PIN.", 403)
    if p:
        return h.json({"ok": True})
    # Không cần PIN (mặc định): mở link là vào. Link cô dâu chú rể có thêm quyền chọn album.
    vai = "cdcr" if loai == "cdcr" else "khach"
    t = KHO.tao_phien(vai, d["id"], KHO.tao_nguoi(d["id"], vai, "Cô dâu chú rể" if vai == "cdcr" else ""), ngay=90)
    h.json({"ok": True}, them=[h.dat_cookie("tk%d" % d["id"], t, 90)])


@tuyen("POST", r"/api/ten")
def api_ten(h):
    b = h.json_vao()
    _, _, p = h.ngu_canh(b.get("ma"))
    if p["vai"] == "khach":
        KHO.dat_ten(p["nguoi"], b.get("ten"))
    h.json({"ok": True})


@tuyen("GET", r"/api/anh")
def api_anh(h):
    d, _, p = h.ngu_canh(h.q.get("ma"))
    kq = {"ds": KHO.ds_anh(d, p), "bia": KHO.bia_khach(d["id"])}
    if p["vai"] == "cdcr":
        kq["so_chon"] = sum(1 for x in kq["ds"] if x["chon"])
    h.json(kq)


@tuyen("GET", r"/a/" + MA + r"/(\d+)/(nho|xem|tai)")
def api_hinh(h, ma, anh_id, loai):
    d, _, p = h.ngu_canh(ma)
    a = KHO.xem_duoc(d, int(anh_id), p)
    if not a:
        raise khong_co("Không có ảnh này.")
    h.gui_anh(a, loai, h.q.get("v"))


@tuyen("GET", r"/api/anh/(\d+)/phien-ban")
def api_ds_ban(h, anh_id):
    d, _, p = h.ngu_canh(h.q.get("ma"))
    if not KHO.xem_duoc(d, int(anh_id), p):
        raise khong_co("Không có ảnh này.")
    h.json({"ds": KHO.ds_phien_ban(int(anh_id)), "luot_con": KHO.luot_con(d, int(anh_id))})


@tuyen("POST", r"/api/tim")
def api_tim(h):
    b = h.json_vao()
    d, _, p = h.ngu_canh(b.get("ma"))
    a = KHO.xem_duoc(d, so(b.get("anh")), p)
    if not a:
        raise khong_co("Không có ảnh này.")
    KHO.dat_tim(a["id"], p["nguoi"], bool(b.get("bat")))
    h.json({"ok": True})


@tuyen("POST", r"/api/chon")
def api_chon(h):
    b = h.json_vao()
    d, _, p = h.ngu_canh(b.get("ma"))
    if p["vai"] != "cdcr":
        raise K.Loi("khong_quyen", "Chỉ cô dâu chú rể chọn ảnh album.", 403)
    a = KHO.xem_duoc(d, so(b.get("anh")), p)
    if not a:
        raise khong_co("Không có ảnh này.")
    KHO.dat_chon(d, a["id"], p["nguoi"], bool(b.get("bat")))
    h.json({"ok": True, "so_chon": len(KHO.thong_ke(d["id"])["album"])})


@tuyen("POST", r"/api/yeu-cau")
def api_tao_yc(h):
    b = h.json_vao()
    d, _, p = h.ngu_canh(b.get("ma"))
    a = KHO.xem_duoc(d, so(b.get("anh")), p)
    if not a:
        raise khong_co("Không có ảnh này.")
    if p["vai"] == "khach" and "ten" in b:
        KHO.dat_ten(p["nguoi"], b.get("ten"))
    i = KHO.tao_yeu_cau(d, a, p, b.get("nut"), b.get("vung"), b.get("ghi_chu"))
    h.json({"ok": True, "id": i, "trang_thai": KHO.yeu_cau(i)["trang_thai"]})


@tuyen("GET", r"/api/yeu-cau")
def api_ds_yc(h):
    d, _, p = h.ngu_canh(h.q.get("ma"))
    ds = KHO.ds_yeu_cau(d["id"], nguoi=None if p["vai"] == "cdcr" else p["nguoi"])
    h.json({"ds": [yc_cong_khai(y, p) for y in ds]})


@tuyen("POST", r"/api/yeu-cau/(\d+)/(dong_y|tu_choi|huy|ung|chua_ung)")
def api_doi_yc(h, i, hanh_dong):
    b = h.json_vao()
    d, _, p = h.ngu_canh(b.get("ma"))
    y = KHO.yeu_cau(int(i))
    if not y or y["du_an"] != d["id"] or (p["vai"] == "khach" and y["nguoi"] != p["nguoi"]):
        raise khong_co("Không có yêu cầu này.")
    den = KHO.doi_trang_thai(y["id"], hanh_dong, p["vai"], p["nguoi"], b.get("loi_nhan"))
    h.json({"ok": True, "trang_thai": den})


@tuyen("POST", r"/api/tim-(?:anh|mat)")
def api_tim_anh(h):
    """Lọc ảnh bằng ảnh đưa vào. kieu=tu_dong (có mặt người -> tìm theo mặt, không -> tìm ảnh giống) | mat | giong.
    anh=<id>: tìm ảnh giống một tấm trong album (không cần tải ảnh lên). Ảnh khách gửi chỉ nằm trong bộ nhớ."""
    d, _, p = h.ngu_canh(h.q.get("ma"))
    kieu = h.q.get("kieu") or ("mat" if h.path.startswith("/api/tim-mat") else "tu_dong")
    if kieu not in ("tu_dong", "mat", "giong"):
        raise K.Loi("kieu", "Kiểu tìm không hợp lệ.")
    cho_xem = KHO.id_xem_duoc(d, p)
    if h.q.get("anh"):                                       # giống một tấm đã có trong album
        a = KHO.xem_duoc(d, so(h.q.get("anh")), p)
        if not a:
            raise khong_co("Không có ảnh này.")
        van = a["van"] or A.van_tep(KHO, KHO.phien_ban(a["id"], 0)["tep_nho"])
        ds = A.tim_giong(KHO, d["id"], van, cho_xem, bo_qua=a["id"], moc_gio=a["chup_luc"])
        return h.json({"kieu": "giong", "ds": [{"anh": i, "s": s} for i, s in ds]})
    du_lieu = h.than(8 * 1024 * 1024)
    if kieu == "mat" and not MAT:
        raise K.Loi("chua_bat", "Tìm bằng khuôn mặt chưa bật trên máy này.", 503)
    if kieu in ("tu_dong", "mat") and MAT:
        chon = h.q.get("chon")
        kq = MAT.tim(d["id"], du_lieu, int(chon) if chon and chon.isdigit() else None)
        if "ds" in kq:
            if p["vai"] == "khach":                           # khách mời: ảnh có mặt mình thì được xem
                KHO.ghi_thay_mat(p["nguoi"], [(a, s) for a, s, _ in kq["ds"]])
            kq.update(kieu="mat", ds=[{"anh": a, "s": round(s, 3), "chac": c} for a, s, c in kq["ds"]])
            return h.json(kq)
        if "chon_mat" in kq or kieu == "mat":
            return h.json(kq)
    try:
        van = A.van_tu_bytes(du_lieu)
    except Exception:
        raise K.Loi("khong_doc_duoc_anh", "Không mở được ảnh này. Bạn chọn ảnh JPG / PNG nhé.")
    del du_lieu
    ds = A.tim_giong(KHO, d["id"], van, cho_xem)
    h.json({"kieu": "giong", "ds": [{"anh": i, "s": s} for i, s in ds], "khong_thay_mat": bool(MAT)})


@tuyen("POST", r"/api/mat/kiem")
def api_mat_kiem(h):
    """Quét camera: khung hình nhỏ -> vị trí các khuôn mặt (để hướng dẫn khách đưa mặt vào giữa). Không lưu gì."""
    h.ngu_canh(h.q.get("ma"))
    if not MAT:
        raise K.Loi("chua_bat", "Tìm bằng khuôn mặt chưa bật trên máy này.", 503)
    h.json(MAT.kiem(h.than(1024 * 1024)))


# ====================== ĐẶT IN ẢNH + THANH TOÁN QR (khách) ======================
def don_cong_khai(o):
    """Đơn in gửi cho trang khách: bỏ đường dẫn tệp nội bộ."""
    return {k: o[k] for k in ("id", "anh", "ten_goc", "phien_ban", "co", "ten_co", "so_luong", "don_gia", "thanh_tien", "ho_ten",
                              "sdt", "nhan", "dia_chi", "ghi_chu", "yeu_cau", "trang_thai", "thanh_toan", "tao_luc", "cap_nhat")
            if k in o}


def tt_cong_khai(t):
    """Một lượt chuyển khoản: kèm chuỗi QR VietQR (chỉ khi còn chờ) + thông tin tài khoản studio."""
    cd = KHO.cai_dat_thanh_toan()
    noi_dung = t["ma"] + " IN ANH"
    kq = {k: t[k] for k in ("id", "ma", "so_tien", "trang_thai", "tao_luc", "xac_nhan_luc", "xac_nhan_boi", "ghi", "don", "phi_giao")}
    kq.update(ngan_hang=T.TEN_NGAN_HANG.get(t["ngan_hang"], t["ngan_hang"]), so_tk=t["so_tk"], ten_tk=cd["ten_tk"],
              noi_dung=noi_dung, tien=T.tien(t["so_tien"]), gia_lap=cd["che_do"] == "gia_lap")
    if t["trang_thai"] == "cho":
        kq["qr"] = T.vietqr(t["ngan_hang"], t["so_tk"], t["so_tien"], noi_dung)
    return kq


@tuyen("GET", r"/api/in")
def api_ds_in(h):
    d, _, p = h.ngu_canh(h.q.get("ma"))
    cd = KHO.cai_dat_thanh_toan()
    ds_tt = KHO.ds_thanh_toan(d["id"], p["nguoi"])
    h.json({"cho_dat_in": bool(d["cho_dat_in"]), "bang_gia": cd["bang_gia"], "phi_giao": cd["phi_giao"], "nhan": K.NHAN_ANH,
            "trang_thai": K.TT_DON, "co_tk": bool(cd["ngan_hang"] and cd["so_tk"]), "gia_lap": cd["che_do"] == "gia_lap",
            "don": [don_cong_khai(o) for o in KHO.ds_don_in(d["id"], p["nguoi"])],
            "thanh_toan": [tt_cong_khai(t) for t in ds_tt if t["trang_thai"] != "huy"][:10]})


@tuyen("POST", r"/api/in")
def api_dat_in(h):
    b = h.json_vao()
    d, _, p = h.ngu_canh(b.get("ma"))
    a = KHO.xem_duoc(d, so(b.get("anh")), p)
    if not a:
        raise khong_co("Không có ảnh này.")
    i = KHO.tao_don_in(d, a, p, b)
    h.json({"ok": True, "id": i, "don": don_cong_khai(KHO.don_in(i))})


@tuyen("POST", r"/api/in/(\d+)/huy")
def api_huy_in(h, i):
    b = h.json_vao()
    d, _, p = h.ngu_canh(b.get("ma"))
    o = KHO.don_in(int(i))
    if not o or o["du_an"] != d["id"] or o["nguoi"] != p["nguoi"]:
        raise khong_co("Không có đơn này.")
    h.json({"ok": True, "trang_thai": KHO.doi_don_in(o["id"], "huy", p["vai"], p["nguoi"])})


@tuyen("POST", r"/api/thanh-toan")
def api_tao_tt(h):
    b = h.json_vao()
    d, _, p = h.ngu_canh(b.get("ma"))
    h.json({"ok": True, "tt": tt_cong_khai(KHO.tao_thanh_toan(d, p["nguoi"]))})


def _tt_cua(h, i, ma):
    d, _, p = h.ngu_canh(ma)
    t = KHO.thanh_toan(int(i))
    if not t or t["du_an"] != d["id"] or t["nguoi"] != p["nguoi"]:
        raise khong_co("Không có lượt thanh toán này.")
    return t


@tuyen("GET", r"/api/thanh-toan/(\d+)")
def api_xem_tt(h, i):
    h.json({"tt": tt_cong_khai(_tt_cua(h, i, h.q.get("ma")))})


@tuyen("POST", r"/api/thanh-toan/(\d+)/gia-lap")
def api_gia_lap_tt(h, i):
    """CHẾ ĐỘ GIẢ LẬP (demo): khách bấm "tôi đã chuyển khoản" -> giả như ngân hàng báo có đúng số tiền.
    Chế độ 'that' thì tắt hẳn đường này: chỉ studio hoặc dịch vụ ngân hàng mới xác nhận được."""
    b = h.json_vao()
    t = _tt_cua(h, i, b.get("ma"))
    if KHO.cai_dat_thanh_toan()["che_do"] != "gia_lap":
        raise K.Loi("khong_gia_lap", "Studio sẽ xác nhận khi nhận được tiền.", 403)
    ghi = "GIẢ LẬP · %s báo có +%s · ND: %s" % (T.TEN_NGAN_HANG.get(t["ngan_hang"], "Ngân hàng"), T.tien(t["so_tien"]), t["ma"] + " IN ANH")
    h.json({"ok": True, "tt": tt_cong_khai(KHO.xac_nhan_thanh_toan(t["id"], "gia_lap", ghi, t["so_tien"]))})


@tuyen("POST", r"/api/ngan-hang/bao-co")
def api_bao_co(h):
    """Chỗ nối dịch vụ báo biến động số dư (Casso, SePay...) sau này: Authorization: Bearer <khoá báo có>,
    thân JSON {noi_dung, so_tien}. Tìm mã LPxxxxxx trong nội dung, đủ tiền thì tự xác nhận đơn."""
    bam = KHO.lay_cai_dat("tt_khoa_bao_co_bam")
    t = (h.headers.get("Authorization") or "")[7:].strip()
    if not bam or not t or not K.hmac.compare_digest(K.bam_token(t), bam):
        raise K.Loi("khoa", "Khoá báo có không đúng.", 401)
    b = h.json_vao()
    try:
        so_tien = int(b.get("so_tien"))
    except (TypeError, ValueError):
        raise K.Loi("so_tien", "Thiếu số tiền.")
    nd = K.sach_chu(b.get("noi_dung"), 300)
    r = KHO.bao_co(nd, so_tien, "Ngân hàng báo có +%s · ND: %s" % (T.tien(so_tien), nd))
    h.json({"ok": True, "khop": bool(r), "thanh_toan": r["id"] if r else None})


# ====================== CHỦ STUDIO ======================
@tuyen("POST", r"/api/qt/vao")
def qt_vao(h):
    b = h.json_vao()
    khoa = "qt-" + h.client_address[0]
    kiem_sai(khoa)
    if not K.dung_mat_khau(str(b.get("mat_khau", ""))[:200], KHO.lay_cai_dat("mat_khau_qt", "")):
        ghi_sai(khoa)
        raise K.Loi("sai", "Mật khẩu chưa đúng.", 403)
    SAI.pop(khoa, None)
    h.json({"ok": True}, them=[h.dat_cookie("tkqt", KHO.tao_phien("qt", ngay=14), 14)])


@tuyen("POST", r"/api/qt/ra")
def qt_ra(h):
    t = h.cookie("tkqt")
    if t:
        KHO.xoa_phien(t)
    h.json({"ok": True}, them=[("Set-Cookie", "tkqt=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")])


@tuyen("POST", r"/api/qt/mat-khau")
def qt_mat_khau(h):
    h.qt()
    b = h.json_vao()
    if not K.dung_mat_khau(str(b.get("cu", ""))[:200], KHO.lay_cai_dat("mat_khau_qt", "")):
        raise K.Loi("sai", "Mật khẩu cũ chưa đúng.", 403)
    moi = str(b.get("moi", ""))
    if not 8 <= len(moi) <= 200:
        raise K.Loi("ngan", "Mật khẩu mới cần ít nhất 8 ký tự.")
    KHO.dat_cai_dat("mat_khau_qt", K.bam_mat_khau(moi))
    h.json({"ok": True})


@tuyen("GET", r"/api/qt/tong")
def qt_tong(h):
    h.qt()
    h.json({"du_an": KHO.ds_du_an(), "tim_mat": bool(MAT), "dia_chi": DIA_CHI,
            "thuong_hieu": KHO.lay_cai_dat("thuong_hieu", "Loop Production"), "lien_he": KHO.lay_cai_dat("lien_he", "")})


@tuyen("POST", r"/api/qt/chung")
def qt_chung(h):
    h.qt()
    b = h.json_vao()
    for k, toi_da in (("thuong_hieu", 60), ("lien_he", 300)):
        if k in b:
            KHO.dat_cai_dat(k, K.sach_chu(b[k], toi_da))
    h.json({"ok": True})


@tuyen("POST", r"/api/qt/du-an")
def qt_tao_du_an(h):
    h.qt()
    b = h.json_vao()
    tm = str(b.get("thu_muc") or "").strip().strip('"').strip("'")
    if not tm or not os.path.isdir(tm):
        raise K.Loi("thu_muc", "Không thấy thư mục ảnh này trên máy chủ. Kiểm lại đường dẫn (ổ đã cắm chưa?).")
    i, pin = KHO.tao_du_an(b.get("co_dau"), b.get("chu_re"), b.get("ngay"), os.path.abspath(tm))
    A.bat_dau_nhap(KHO, i)
    h.json({"id": i, "pin": pin})


def _du_an(i):
    d = KHO.du_an(int(i))
    if not d:
        raise khong_co("Không có dự án này.")
    return d


@tuyen("GET", r"/api/qt/du-an/(\d+)")
def qt_du_an(h, i):
    h.qt()
    d = _du_an(i)
    d.pop("pin_bam", None)
    h.json({"du_an": d, "thong_ke": KHO.thong_ke(d["id"]), "nhap": A.VIEC.get(d["id"]), "dia_chi": DIA_CHI,
            "bo": KHO.ds_bo(d["id"]), "bia": KHO.bia_quan_ly(d["id"]),
            "mat": MAT.tinh_trang(d["id"]) if MAT else None,
            "tim_mat": bool(MAT), "trang_thai": K.TRANG_THAI,
            "nut": [{"ma": m, "nhan": n, "muc": c} for m, n, c in K.NUT]})


@tuyen("POST", r"/api/qt/du-an/(\d+)/cai-dat")
def qt_cai_dat(h, i):
    h.qt()
    d = _du_an(i)
    KHO.doi_cai_dat_du_an(d["id"], h.json_vao())
    h.json({"ok": True})


@tuyen("POST", r"/api/qt/du-an/(\d+)/ten-album")
def qt_ten_album(h, i):
    h.qt()
    d = _du_an(i)
    KHO.dat_ten_bo(d["id"], h.json_vao().get("ten"))
    h.json({"bo": KHO.ds_bo(d["id"])})


@tuyen("POST", r"/api/qt/du-an/(\d+)/anh-bia")
def qt_anh_bia(h, i):
    h.qt()
    d = _du_an(i)
    KHO.dat_anh_bia(d["id"], h.json_vao())
    h.json({"bia": KHO.bia_quan_ly(d["id"])})


@tuyen("POST", r"/api/qt/du-an/(\d+)/pin")
def qt_pin(h, i):
    h.qt()
    h.json({"pin": KHO.doi_pin(_du_an(i)["id"])})


@tuyen("POST", r"/api/qt/du-an/(\d+)/nhap")
def qt_nhap(h, i):
    h.qt()
    d = _du_an(i)
    b = h.json_vao()
    tm = str(b.get("thu_muc") or "").strip().strip('"').strip("'")
    if tm:
        if not os.path.isdir(tm):
            raise K.Loi("thu_muc", "Không thấy thư mục ảnh này trên máy chủ.")
        with KHO.ghi() as c:
            c.execute("UPDATE du_an SET thu_muc=? WHERE id=?", (os.path.abspath(tm), d["id"]))
    if not A.bat_dau_nhap(KHO, d["id"]):
        raise K.Loi("dang_nhap", "Đang nhập ảnh, chờ xong đợt này nhé.", 409)
    h.json({"ok": True})


@tuyen("GET", r"/api/qt/du-an/(\d+)/yeu-cau")
def qt_ds_yc(h, i):
    h.qt()
    d = _du_an(i)
    h.json({"ds": KHO.ds_yeu_cau(d["id"], trang_thai=h.q.get("trang_thai"))})


@tuyen("GET", r"/api/qt/du-an/(\d+)/album\.txt")
def qt_album(h, i):
    h.qt()
    d = _du_an(i)
    dong = [a["duong_goc"] for a in KHO.thong_ke(d["id"])["album"]]
    b = ("\n".join(dong) + "\n").encode("utf-8")
    h._dau(200, "text/plain; charset=utf-8", len(b),
           [("Cache-Control", "no-store"), ("Content-Disposition", 'attachment; filename="album_du_an_%d.txt"' % d["id"])])
    h.wfile.write(b)


@tuyen("GET", r"/api/qt/yeu-cau/(\d+)")
def qt_yc(h, i):
    h.qt()
    y = KHO.yeu_cau(int(i))
    if not y:
        raise khong_co("Không có yêu cầu này.")
    d = KHO.du_an(y["du_an"])
    h.json({"yc": y, "lich_su": KHO.lich_su(y["id"]), "phien_ban": KHO.ds_phien_ban(y["anh"], chi_cong_khai=False),
            "thu_muc": d["thu_muc"], "luot_con": KHO.luot_con(d, y["anh"]), "che_do": KHO.che_do(y)})


@tuyen("POST", r"/api/qt/yeu-cau/(\d+)/(bat_dau|tu_choi)")
def qt_doi_yc(h, i, hanh_dong):
    h.qt()
    b = h.json_vao()
    h.json({"ok": True, "trang_thai": KHO.doi_trang_thai(int(i), hanh_dong, "qt", None, b.get("loi_nhan"))})


@tuyen("POST", r"/api/qt/yeu-cau/(\d+)/ban-sua")
def qt_ban_sua(h, i):
    h.qt()
    y = KHO.yeu_cau(int(i))
    if not y:
        raise khong_co("Không có yêu cầu này.")
    if y["trang_thai"] not in K.SUA_TAY_DUOC:
        raise K.Loi("khong_doi", "Yêu cầu này không còn chờ sửa.", 409)
    so_ban = A.nhan_ban_sua(KHO, y, h.than(A.TOI_DA_TAI_LEN))
    h.json({"ok": True, "phien_ban": so_ban})


@tuyen("POST", r"/api/qt/yeu-cau/(\d+)/duyet")
def qt_duyet(h, i):
    h.qt()
    KHO.duyet(int(i))
    h.json({"ok": True, "trang_thai": "da_dang"})


@tuyen("POST", r"/api/qt/yeu-cau/(\d+)/dung_lai")
def qt_dung_lai(h, i):
    h.qt()
    KHO.dung_lai(int(i), h.json_vao().get("he_so"))
    h.json({"ok": True, "trang_thai": "moi"})


@tuyen("POST", r"/api/qt/yeu-cau/(\d+)/lam_tay")
def qt_lam_tay(h, i):
    h.qt()
    h.json({"ok": True, "trang_thai": KHO.doi_trang_thai(int(i), "lam_tay", "qt")})


@tuyen("GET", r"/api/qt/may")
def qt_may(h):
    h.qt()
    h.json({"may": may_trang_thai(), "tam_dung": KHO.lay_cai_dat("tam_dung", "0") == "1", "quyen": KHO.quyen(),
            "co_khoa": bool(KHO.lay_cai_dat("khoa_may_bam")),
            "nut": [{"ma": m, "nhan": n, "muc": c} for m, n, c in K.NUT]})


@tuyen("POST", r"/api/qt/may")
def qt_dat_may(h):
    h.qt()
    b = h.json_vao()
    if "tam_dung" in b:
        KHO.dat_cai_dat("tam_dung", "1" if b["tam_dung"] else "0")
    if "quyen" in b:
        KHO.dat_quyen(b["quyen"])
    h.json({"ok": True})


@tuyen("POST", r"/api/qt/khoa-may")
def qt_khoa_may(h):
    """Tạo khoá mới cho máy sửa (chỉ hiện một lần). Khoá cũ hết dùng."""
    h.qt()
    k = secrets.token_urlsafe(24)
    KHO.dat_cai_dat("khoa_may_bam", K.bam_token(k))
    h.json({"khoa": k})


@tuyen("GET", r"/api/qt/thanh-toan")
def qt_cd_tt(h):
    h.qt()
    h.json({"cai_dat": KHO.cai_dat_thanh_toan(), "ngan_hang": [{"bin": b, "ten": t, "day_du": f} for b, t, f in T.NGAN_HANG],
            "co_khoa_bao_co": bool(KHO.lay_cai_dat("tt_khoa_bao_co_bam"))})


@tuyen("POST", r"/api/qt/thanh-toan")
def qt_dat_cd_tt(h):
    h.qt()
    KHO.dat_cai_dat_thanh_toan(h.json_vao(), T.TEN_NGAN_HANG)
    cd = KHO.cai_dat_thanh_toan()
    if cd["ngan_hang"] and cd["so_tk"]:
        T.vietqr(cd["ngan_hang"], cd["so_tk"], 1000, "LPTHU000")      # tự kiểm: tạo được mã QR
    h.json({"ok": True})


@tuyen("POST", r"/api/qt/khoa-bao-co")
def qt_khoa_bao_co(h):
    """Khoá cho dịch vụ báo biến động số dư gọi /api/ngan-hang/bao-co (chỉ hiện một lần)."""
    h.qt()
    k = secrets.token_urlsafe(24)
    KHO.dat_cai_dat("tt_khoa_bao_co_bam", K.bam_token(k))
    h.json({"khoa": k})


@tuyen("GET", r"/api/qt/du-an/(\d+)/in")
def qt_ds_in(h, i):
    h.qt()
    d = _du_an(i)
    h.json({"don": KHO.ds_don_in(d["id"]), "thanh_toan": KHO.ds_thanh_toan(d["id"]), "trang_thai": K.TT_DON,
            "tt_thanh_toan": K.TT_THANH_TOAN, "nhan": K.NHAN_ANH, "ngan_hang": T.TEN_NGAN_HANG,
            "gia_lap": KHO.cai_dat_thanh_toan()["che_do"] == "gia_lap"})


@tuyen("POST", r"/api/qt/in/(\d+)/(da_in|da_giao|huy)")
def qt_doi_in(h, i, hanh_dong):
    h.qt()
    h.json({"ok": True, "trang_thai": KHO.doi_don_in(int(i), hanh_dong, "qt")})


@tuyen("POST", r"/api/qt/thanh-toan/(\d+)/(xac-nhan|gia-lap)")
def qt_xac_nhan_tt(h, i, cach):
    """xac-nhan: studio đã xem app ngân hàng thấy tiền vào · gia-lap: giả như ngân hàng báo có (thử / demo)."""
    h.qt()
    t = KHO.thanh_toan(int(i))
    if not t:
        raise khong_co("Không có lượt thanh toán này.")
    b = h.json_vao()
    if cach == "gia-lap":
        ghi = "GIẢ LẬP · %s báo có +%s · ND: %s IN ANH" % (T.TEN_NGAN_HANG.get(t["ngan_hang"], "Ngân hàng"), T.tien(t["so_tien"]), t["ma"])
        r = KHO.xac_nhan_thanh_toan(t["id"], "gia_lap", ghi, t["so_tien"])
    else:
        r = KHO.xac_nhan_thanh_toan(t["id"], "qt", K.sach_chu(b.get("ghi"), 200) or "Studio xác nhận đã nhận %s" % T.tien(t["so_tien"]))
    h.json({"ok": True, "trang_thai": r["trang_thai"]})


@tuyen("GET", r"/api/qt/du-an/(\d+)/in\.csv")
def qt_in_csv(h, i):
    """Danh sách in (mở bằng Excel): đơn đã thanh toán, chưa in."""
    import csv
    import io
    h.qt()
    d = _du_an(i)
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(["Đơn", "Tệp ảnh", "Bản", "Cỡ", "Số lượng", "Họ tên", "SĐT", "Nhận", "Địa chỉ", "Ghi chú", "Trạng thái"])
    for o in KHO.ds_don_in(d["id"]):
        if o["trang_thai"] in ("da_tt", "cho_tt"):
            w.writerow([o["id"], o["duong_goc"], o["phien_ban"], o["ten_co"], o["so_luong"], o["ho_ten"], o["sdt"],
                        K.NHAN_ANH.get(o["nhan"], o["nhan"]), o["dia_chi"], o["ghi_chu"], K.TT_DON.get(o["trang_thai"])])
    b = ("﻿" + f.getvalue()).encode("utf-8")      # BOM: Excel đọc đúng tiếng Việt
    h._dau(200, "text/csv; charset=utf-8", len(b),
           [("Cache-Control", "no-store"), ("Content-Disposition", 'attachment; filename="don_in_du_an_%d.csv"' % d["id"])])
    h.wfile.write(b)


# ====================== MÁY SỬA (Mac, tự gọi ra; trang không gọi vào Mac) ======================
MAY = {"luc": 0, "trang_thai": "", "ly_do": "", "phien_ban": "", "viec": None}


def may_trang_thai():
    m = dict(MAY)
    m["truc_tuyen"] = bool(m["luc"]) and time.time() - m["luc"] < 120
    return m


def xac_may(h):
    bam = KHO.lay_cai_dat("khoa_may_bam")
    t = (h.headers.get("Authorization") or "")[7:].strip()
    if not bam or not t or not K.hmac.compare_digest(K.bam_token(t), bam):
        raise K.Loi("khoa_may", "Khoá máy sửa không đúng (tạo khoá trong trang quản lý > Máy sửa).", 401)
    MAY["luc"] = time.time()


def viec_cua_may(i):
    y = KHO.yeu_cau(int(i))
    if not y:
        raise khong_co("Không có việc này.")
    return y


@tuyen("POST", r"/api/may/nhip")
def may_nhip(h):
    xac_may(h)
    b = h.json_vao()
    MAY.update(trang_thai=K.sach_chu(b.get("trang_thai"), 40), ly_do=K.sach_chu(b.get("ly_do"), 200),
               phien_ban=K.sach_chu(b.get("phien_ban"), 40), viec=b.get("viec") if isinstance(b.get("viec"), int) else None)
    h.json({"ok": True, "tam_dung": KHO.lay_cai_dat("tam_dung", "0") == "1"})


@tuyen("POST", r"/api/may/nhan")
def may_nhan(h):
    xac_may(h)
    h.json_vao()
    v = KHO.nhan_viec()
    if v and not v["anh"]["van"]:                 # ảnh nhập trước khi có dấu vân: tính bù
        v["anh"]["van"] = A.van_tep(KHO, KHO.phien_ban(v["anh"]["id"], 0)["tep_nho"])
    h.json({"viec": v})


@tuyen("GET", r"/api/may/gop-y")
def may_gop_y(h):
    """Yêu cầu chưa ghi vào "Góp ý khách" của Loop. Lời khách (ghi_chu) đi kèm: Loop chỉ HIỆN cho người chỉnh đọc."""
    xac_may(h)
    ds = KHO.ds_chua_gui_loop()
    for r in ds:
        if not r["van"]:                          # ảnh nhập trước khi có dấu vân: tính bù
            r["van"] = A.van_tep(KHO, KHO.phien_ban(r["anh_id"], 0)["tep_nho"])
    h.json({"yeu_cau": ds})


@tuyen("POST", r"/api/may/gop-y/(\d+)/da-gui")
def may_da_gui_loop(h, i):
    xac_may(h)
    h.json_vao()
    KHO.da_gui_loop(int(i))
    h.json({"ok": True})


@tuyen("GET", r"/api/may/anh/(\d+)/(nho|xem)")
def may_hinh(h, i, loai):
    xac_may(h)
    a = KHO.anh(int(i))
    if not a:
        raise khong_co("Không có ảnh này.")
    h.gui_anh(a, loai, h.q.get("v"), cho_nhap=True)


@tuyen("POST", r"/api/may/viec/(\d+)/nhap")
def may_nhap(h, i):
    """Thân = ảnh JPEG bản nháp. Đầu X-Ghi = JSON (base64) máy ghi lại: thông số đã đổi, tự kiểm, thời gian."""
    xac_may(h)
    y = viec_cua_may(i)
    try:
        ghi = json.loads(base64.b64decode(h.headers.get("X-Ghi") or "e30=").decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise K.Loi("ghi", "Phần ghi của máy không đọc được.")
    if y["trang_thai"] != "dang_dung":
        raise K.Loi("khong_doi", "Việc này không còn giao cho máy.", 409)
    so_ban, tt = A.nhan_ban_nhap(KHO, y, h.than(A.TOI_DA_TAI_LEN), ghi if isinstance(ghi, dict) else {},
                                 h.headers.get("X-Tu-Kiem") == "dat")
    h.json({"ok": True, "phien_ban": so_ban, "trang_thai": tt})


@tuyen("POST", r"/api/may/viec/(\d+)/cho")
def may_cho(h, i):
    xac_may(h)
    b = h.json_vao()
    KHO.bao_cho(int(i), b.get("ly_do"), b.get("phut") or 30)
    h.json({"ok": True})


@tuyen("POST", r"/api/may/viec/(\d+)/tay")
def may_tay(h, i):
    xac_may(h)
    KHO.bao_lam_tay(int(i), h.json_vao().get("ly_do"))
    h.json({"ok": True})


@tuyen("POST", r"/api/qt/anh/(\d+)/phien-ban")
def qt_dat_ban(h, i):
    h.qt()
    KHO.dat_phien_ban(int(i), so(h.json_vao().get("so")))
    h.json({"ok": True})


@tuyen("GET", r"/qt/a/(\d+)/(nho|xem|tai|goc)")
def qt_hinh(h, i, loai):
    h.qt()
    a = KHO.anh(int(i))
    if not a:
        raise khong_co("Không có ảnh này.")
    h.gui_anh(a, loai, h.q.get("v"), cho_nhap=True)     # studio xem cả bản nháp


# ====================== KHỞI ĐỘNG ======================
def dia_chi_lan():
    """IP của máy trong mạng Wi-Fi (mở socket UDP để hỏi hệ điều hành, không gửi gói nào)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main():
    global KHO, MAT, DIA_CHI, TRANG_CHU
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Máy chủ trang khách")
    ap.add_argument("--cong", type=int, default=8100)
    ap.add_argument("--nghe", default="0.0.0.0", help="0.0.0.0 = mọi máy trong Wi-Fi; 127.0.0.1 = chỉ máy này")
    ap.add_argument("--du-lieu", help="thư mục dữ liệu (mặc định: DU_LIEU cạnh thư mục TRANG)")
    ap.add_argument("--doi-mat-khau", action="store_true")
    ap.add_argument("--trang-chu", help="thư mục trang web studio (mặc định: duong_dan.json trang_studio)")
    a = ap.parse_args()
    KHO = K.Kho(a.du_lieu)
    if a.doi_mat_khau or not KHO.lay_cai_dat("mat_khau_qt"):
        mk = secrets.token_urlsafe(9)
        KHO.dat_cai_dat("mat_khau_qt", K.bam_mat_khau(mk))
        print("Mật khẩu trang quản lý (chỉ hiện lần này; đổi được trong trang quản lý):  " + mk, flush=True)
        if a.doi_mat_khau:
            return
    try:
        if a.trang_chu:
            TRANG_CHU = os.path.abspath(a.trang_chu)
        else:
            sys.path.insert(0, os.path.dirname(GOC))
            import duong_dan
            TRANG_CHU = duong_dan.lay("trang_studio")
        print("Trang web studio: " + TRANG_CHU, flush=True)
    except Exception as e:
        print("Trang web studio: KHÔNG có (%s) – địa chỉ / về trang quản lý" % e, flush=True)
    if M and os.environ.get("TK_TAT_MAT"):
        print("Tìm bằng khuôn mặt: TẮT (TK_TAT_MAT)", flush=True)
    elif M:
        try:
            MAT = M.BoTimMat(KHO)
            MAT.bat_dau()
        except Exception as e:
            MAT = None
            print("Tìm bằng khuôn mặt: TẮT (%s)" % e, flush=True)
    else:
        print("Tìm bằng khuôn mặt: TẮT (máy này chưa có opencv / numpy)", flush=True)
    DIA_CHI = "http://%s:%d" % (dia_chi_lan() if a.nghe == "0.0.0.0" else a.nghe, a.cong)
    srv = ThreadingHTTPServer((a.nghe, a.cong), XuLy)
    srv.daemon_threads = True
    print("Trang khách đang chạy. Dữ liệu: %s\nTrang quản lý: %s/quan-ly\nDừng: Ctrl + C"
          % (KHO.thu_muc, DIA_CHI), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
