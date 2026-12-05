#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MÁY SỬA – chạy trên máy Mac, cạnh Loop Retouch. Tự gọi ra trang khách để lấy việc (trang KHÔNG gọi vào Mac),
dựng bản nháp bằng BẢN SAO Loop trong lồng macOS, nộp lại cho studio duyệt.

  python3 may_sua.py              chạy mãi, chỉ làm khi Loop + Evoto rảnh 10 phút liền (Ctrl + C dừng)
  python3 may_sua.py mot          làm tối đa 1 việc rồi thoát (để thử)
  python3 may_sua.py xem          Loop bận không, nối được trang không, ghép được bao nhiêu phiên Loop
  python3 may_sua.py chep-lai     chép lại bản sao Loop (sau khi Loop nâng cấp; Loop phải rảnh)
  thêm --loop-gia                 dựng bằng Pillow thay Loop (chỉ để thử đường nối trên máy không có Loop)

Cấu hình: cau_hinh.json cạnh tệp này: {"dia_chi": "http://<máy chạy trang>:8100", "khoa": "<khoá trong trang quản lý>"}
(KHÔNG ghi khoá vào sổ). Dữ liệu riêng của máy: du_lieu/ (có đường dẫn ảnh khách: chỉ để trên máy này).
Luật: không sửa code Loop, không ghi vào dữ liệu Loop (TRỪ gop_y_khach.json của dự án: gop_y_loop.py, người dùng
chốt 04/12/2026), không ghi đè ảnh gốc, Loop bận thì tắt việc của mình ngay.
  python3 may_sua.py gop-y        ghi ngay các yêu cầu mới vào "Góp ý khách" của Loop rồi thoát"""
import base64
import glob
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.dirname(GOC))
import duong_dan     # noqa: E402
import ghep          # noqa: E402
import gop_y_loop    # noqa: E402
import nhuong        # noqa: E402
import quy_doi       # noqa: E402

PHIEN_BAN = "may-sua-1"
RANH = int(os.environ.get("TK_RANH", 600))        # Loop phải rảnh bấy nhiêu giây liền mới bắt đầu
DL = os.path.join(GOC, "du_lieu")
NK = os.path.join(GOC, "may_sua.log")


def log(s):
    s = time.strftime("%d/%m %H:%M:%S ") + s
    with open(NK, "a", encoding="utf-8") as f:
        f.write(s + "\n")
    print(s, flush=True)


class Cho(Exception):
    """Chưa làm được lúc này (ổ chưa cắm, Loop bận...): trả việc, thử lại sau `phut` phút."""

    def __init__(self, ly_do, phut=30):
        super().__init__(ly_do)
        self.phut = phut


# ---------------------------------------------------------------- nói chuyện với trang
class Trang:
    def __init__(self, dia_chi, khoa):
        self.goc, self.khoa = dia_chi.rstrip("/"), khoa

    def goi(self, duong, than=None, dau=None):
        h = {"Authorization": "Bearer " + self.khoa, "X-TK": "1"}
        h.update(dau or {})
        du = None
        if than is not None:
            du = than if isinstance(than, bytes) else json.dumps(than).encode()
            h["Content-Type"] = "image/jpeg" if isinstance(than, bytes) else "application/json"
        r = urllib.request.Request(self.goc + duong, data=du, headers=h, method="POST" if than is not None else "GET")
        try:
            with urllib.request.urlopen(r, timeout=60) as res:
                b = res.read()
                return json.loads(b) if "json" in (res.headers.get("Content-Type") or "") else b
        except urllib.error.HTTPError as e:
            try:
                j = json.loads(e.read())
            except ValueError:
                j = {}
            raise RuntimeError("trang trả %d: %s" % (e.code, j.get("loi_nhan", ""))) from None

    def nhip(self, trang_thai, ly_do="", viec=None):
        return self.goi("/api/may/nhip", {"trang_thai": trang_thai, "ly_do": ly_do, "phien_ban": PHIEN_BAN, "viec": viec})

    def nhan(self):
        return self.goi("/api/may/nhan", {}).get("viec")

    def nop(self, i, jpg, ghi, dat):
        return self.goi("/api/may/viec/%d/nhap" % i, jpg, {
            "X-Ghi": base64.b64encode(json.dumps(ghi, ensure_ascii=False).encode()).decode(),
            "X-Tu-Kiem": "dat" if dat else "khong"})

    def cho(self, i, ly_do, phut):
        return self.goi("/api/may/viec/%d/cho" % i, {"ly_do": ly_do[:200], "phut": phut})

    def tay(self, i, ly_do):
        return self.goi("/api/may/viec/%d/tay" % i, {"ly_do": ly_do[:200]})

    def gop_y(self):
        return self.goi("/api/may/gop-y").get("yeu_cau") or []

    def da_gui_loop(self, i):
        return self.goi("/api/may/gop-y/%d/da-gui" % i, {})


# ---------------------------------------------------------------- dựng bằng Loop (bản sao, trong lồng)
class LoopThat:
    """Dựng bằng bản sao Loop trên Mac (cách gọi như THU SUA/sua.py). CHƯA chạy với Loop thật."""
    TEN = "loop"

    def __init__(self):
        self.ban_sao = os.path.join(GOC, "ban_sao")

    def du_lieu(self):
        return duong_dan.lay("du_lieu_retouch")

    def chep(self, ep=False):
        """Chép code + mô hình Loop sang ban_sao/ (CHỈ ĐỌC Loop). Không chép GFPGAN (luật Loop: không tự bật)."""
        L = os.path.join(duong_dan.lay("loop_retouch"), "loop_retouch")
        if os.path.exists(os.path.join(self.ban_sao, "XONG")) and not ep:
            return 0
        ds = [f for f in glob.glob(os.path.join(glob.escape(L), "*")) if os.path.isfile(f)
              and not os.path.basename(f).startswith(("GFPGAN", "._"))]
        for t in ("mau_raw", "mau_ai", "ICC", "NHAN DIEN", "CLIP"):
            ds += [f for f in glob.glob(os.path.join(glob.escape(L), t, "**"), recursive=True) if os.path.isfile(f)]
        for f in ds:
            self._chep_tep(f, os.path.join(self.ban_sao, os.path.relpath(f, L)))
        with open(os.path.join(self.ban_sao, "XONG"), "w") as h:
            h.write(time.strftime("%Y-%m-%d %H:%M"))
        return len(ds)

    @staticmethod
    def _chep_tep(a, b):
        if os.path.exists(b) and os.path.getsize(b) == os.path.getsize(a):
            return
        os.makedirs(os.path.dirname(b), exist_ok=True)
        shutil.copyfile(a, b + ".tam")
        os.replace(b + ".tam", b)

    def chep_mau(self, ts):
        """Bảng màu đã học (CAI SAN) mà phiên chỉnh này cần: chép riêng từng tệp."""
        L = os.path.join(duong_dan.lay("loop_retouch"), "loop_retouch")
        ds = []
        if ts.get("lut"):
            ds += glob.glob(glob.escape(os.path.join(L, "CAI SAN", ts["lut"][:-5])) + ".*")
        if ts.get("cd_tep"):
            ds.append(os.path.join(L, "CAI SAN", ts["cd_tep"]))
        for f in ds:
            if os.path.exists(f):
                self._chep_tep(f, os.path.join(self.ban_sao, os.path.relpath(f, L)))

    def dung(self, duong, ts, kh, vung):
        if not nhuong.LA_MAC:
            raise ghep.quy_doi.CanTay("máy này không phải Mac: Loop không chạy được")
        if not os.path.exists(duong):
            raise Cho("chưa thấy ảnh gốc RAW (ổ chưa cắm?)", 30)
        self.chep()
        self.chep_mau(ts)
        os.makedirs(os.path.join(DL, "viec"), exist_ok=True)
        os.makedirs(os.path.join(DL, "loop_tam"), exist_ok=True)
        tep = os.path.join(DL, "viec", "viec.json")
        ra = os.path.join(DL, "viec", "ra.jpg")
        for f in (ra, tep + ".kq.json"):
            if os.path.exists(f):
                os.remove(f)
        with open(tep, "w", encoding="utf-8") as h:
            json.dump({"duong": duong, "ts": ts, "ke_hoach": kh, "vung": vung, "ra": ra}, h, ensure_ascii=False)
        py = os.path.join(duong_dan.lay("python_retouch"), "bin", "python")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OPENCV_LOG_LEVEL="ERROR", MPLCONFIGDIR=os.path.join(DL, "mpl"))
        p = subprocess.Popen(
            ["/usr/sbin/taskpolicy", "-b", "/usr/bin/nice", "-n", "20", "/usr/bin/sandbox-exec",
             "-D", "CHO=" + os.path.realpath(GOC), "-D", "LOOP=" + os.path.realpath(duong_dan.lay("loop_retouch")),
             "-D", "DULIEU=" + os.path.realpath(self.du_lieu()), "-f", os.path.join(GOC, "long.sb"),
             py, os.path.join(GOC, "dung.py"), tep],
            env=env, start_new_session=True, stdout=open(os.path.join(GOC, "dung.log"), "a"), stderr=subprocess.STDOUT)
        t = time.time()
        try:
            while p.poll() is None:
                time.sleep(2)
                b = nhuong.ban(1)
                if not b and time.time() - t > 1800:
                    b = "dựng quá 30 phút"
                if b:
                    raise Cho("nhường Loop: " + b, 15)
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
        try:
            with open(tep + ".kq.json", encoding="utf-8") as h:
                kq = json.load(h)
        except (OSError, ValueError):
            raise Cho("dựng hỏng (xem MAY SUA/dung.log)", 60)
        if kq.get("loi") == "tay":
            raise ghep.quy_doi.CanTay(kq["ly_do"])
        if kq.get("loi"):
            raise Cho(kq.get("ly_do", "dựng hỏng"), 60)
        with open(ra, "rb") as h:
            return h.read(), kq


class LoopGia:
    """Chỉ để thử đường nối trên máy không có Loop: 'dựng' bằng Pillow (đổi độ sáng theo phoi_sang).
    Dữ liệu Loop giả nằm ở TK_LOOP_GIA (cùng cấu trúc du_an/*/phien/*.json + anh_nho/)."""
    TEN = "gia"

    def du_lieu(self):
        return os.environ["TK_LOOP_GIA"]

    def chep(self, ep=False):
        return 0

    def dung(self, duong, ts, kh, vung):
        from PIL import Image, ImageEnhance
        if not os.path.exists(duong):
            raise Cho("chưa thấy ảnh gốc (ổ chưa cắm?)", 30)
        moi, thong_so = quy_doi.ap(ts, kh, quy_doi.gia_tri_mac_dinh(ts))
        t = time.time()
        with Image.open(duong) as im:
            im = im.convert("RGB")
            im.thumbnail((2048, 2048))
            k = 2 ** (float(moi.get("phoi_sang", 0)) - float(ts.get("phoi_sang", 0)))
            out = ImageEnhance.Brightness(im).enhance(k)
        b = io.BytesIO()
        out.save(b, "JPEG", quality=90)
        return b.getvalue(), {"giay": round(time.time() - t, 2), "cung_co": True, "doi_tb": 5.0, "phan_tram_doi": 40.0,
                              "lap_lai_giong": True, "moi": moi, "thong_so": thong_so}


# ---------------------------------------------------------------- một việc
def tu_kiem(kq, nut, moi, ts):
    """Đổi đúng chỗ chưa: có đổi thật; dựng lại ra giống hệt; xoá vật thì ngoài vùng khoanh gần như không đổi."""
    loi = []
    co_khung = any(moi.get(k) != ts.get(k) for k in ("xoay", "phong", "dich_ngang", "dich_doc"))
    if not kq.get("cung_co") and not co_khung:
        loi.append("cỡ ảnh đổi bất thường")
    if kq.get("cung_co") and kq.get("doi_tb", 0) < 0.3:
        loi.append("ảnh gần như không đổi")
    if not kq.get("lap_lai_giong", True):
        loi.append("dựng lại không ra giống hệt")
    if "xoa_vat" in nut and kq.get("ngoai_vung_doi", 0) > 1.5:
        loi.append("ngoài vùng khoanh đổi %.1f%%" % kq["ngoai_vung_doi"])
    return {"dat": not loi, "ghi": "; ".join(loi)}


class MaySua:
    def __init__(self, trang, loop):
        self.trang, self.loop = trang, loop
        self.chi_muc = None
        self.nap_luc = 0.0
        self.hoan_loop = {}                                   # yêu cầu chưa ghép được -> lúc thử lại
        self.tep_ban = os.path.join(DL, "ban_may.json")     # thông số máy đã dùng cho từng bản: (ảnh, bản) -> ts

    def ban_may(self):
        try:
            with open(self.tep_ban, encoding="utf-8") as h:
                return json.load(h)
        except (OSError, ValueError):
            return {}

    def nap_chi_muc(self):
        try:
            self.chi_muc = ghep.ChiMuc(self.loop.du_lieu())
        except duong_dan.KhongThay as e:
            raise Cho(str(e), 30)
        n = self.chi_muc.nap()
        log("đọc %d phiên chỉnh của Loop" % n)
        return n

    def lam(self, v):
        i = v["id"]
        self.trang.nhip("dang_dung", "", i)
        try:
            if v["nguon_ban_goc"] == "tay":
                raise quy_doi.CanTay("khách góp ý trên bản studio sửa tay")
            if self.chi_muc is None:
                self.nap_chi_muc()
            try:
                u, cach, diem = self.chi_muc.tim(v["anh"]["ten_goc"], v["anh"]["van"])
            except quy_doi.CanTay:
                self.nap_chi_muc()                    # Loop có thể vừa thêm dự án: đọc lại một lần
                u, cach, diem = self.chi_muc.tim(v["anh"]["ten_goc"], v["anh"]["van"])
            ts = u["ts"]
            if v["nguon_ban_goc"] == "may":
                ts = self.ban_may().get("%d:%d" % (v["anh"]["id"], v["phien_ban_goc"]))
                if ts is None:
                    raise quy_doi.CanTay("máy không còn nhớ thông số của bản %d" % v["phien_ban_goc"])
            kh = quy_doi.ke_hoach(ts, v["nut"], v["vung"], v["he_so"], v["rong"], v["cao"])
            jpg, kq = self.loop.dung(u["duong"], ts, kh, v["vung"] if "xoa_vat" in v["nut"] else [])
            moi = kq["moi"]
            tk = tu_kiem(kq, v["nut"], moi, ts)
            ghi = {"thong_so": kq["thong_so"], "tu_kiem": tk, "giay": kq.get("giay"), "ghep": cach, "diem_ghep": diem,
                   "anh_goc": os.path.basename(u["duong"]), "loop": self.loop.TEN, "may": PHIEN_BAN}
            r = self.trang.nop(i, jpg, ghi, tk["dat"])
            bm = self.ban_may()
            bm["%d:%d" % (v["anh"]["id"], r["phien_ban"])] = moi
            os.makedirs(DL, exist_ok=True)
            with open(self.tep_ban + ".tam", "w", encoding="utf-8") as h:
                json.dump(bm, h)
            os.replace(self.tep_ban + ".tam", self.tep_ban)
            log("việc %d: nộp bản %d (%s, %s, %ss)" % (i, r["phien_ban"], r["trang_thai"], "đạt" if tk["dat"] else tk["ghi"], kq.get("giay")))
            return r["trang_thai"]
        except quy_doi.CanTay as e:
            log("việc %d: cần làm tay – %s" % (i, e))
            self._goi_an_toan(self.trang.tay, i, str(e))
            return "lam_tay"
        except Cho as e:
            log("việc %d: chờ %d phút – %s" % (i, e.phut, e))
            self._goi_an_toan(self.trang.cho, i, str(e), e.phut)
            return "cho"
        except Exception as e:
            log("việc %d: LỖI %s\n%s" % (i, e, traceback.format_exc()))
            self._goi_an_toan(self.trang.cho, i, "lỗi máy sửa: %s" % str(e)[:150], 60)
            return "loi"

    def gui_loop(self):
        """Ghi yêu cầu mới của trang vào "Góp ý khách" của Loop (ngay, không chờ Loop rảnh: chỉ đọc vài JSON + ghi
        một tệp nhỏ). Ảnh chưa ghép được với Loop: thử lại sau 10 phút (Loop có thể vừa thêm dự án)."""
        bay_gio = time.time()
        ds = [y for y in self.trang.gop_y() if self.hoan_loop.get(y["id"], 0) <= bay_gio]
        if not ds:
            return 0
        if self.chi_muc is None or bay_gio - self.nap_luc > 300 and any(y["id"] in self.hoan_loop for y in ds):
            self.nap_chi_muc()
            self.nap_luc = bay_gio
        so = 0
        for y in ds:
            try:
                u, _, _ = self.chi_muc.tim(y["ten_goc"], y["van"])
                moi = gop_y_loop.ghi(self.loop.du_lieu(), u.get("du_an"), u["duong"], y)
                self.trang.da_gui_loop(y["id"])
                self.hoan_loop.pop(y["id"], None)
                so += moi
                log("góp ý %d -> Loop dự án %s, ảnh %s%s" % (y["id"], u.get("du_an"), os.path.basename(u["duong"]),
                                                          "" if moi else " (đã có)"))
            except quy_doi.CanTay as e:
                if y["id"] not in self.hoan_loop:
                    log("góp ý %d (%s): chưa gửi được vào Loop – %s; thử lại mỗi 10 phút" % (y["id"], y["ten_goc"], e))
                self.hoan_loop[y["id"]] = bay_gio + 600
            except Exception as e:
                log("góp ý %d: LỖI ghi vào Loop %s" % (y["id"], e))
                self.hoan_loop[y["id"]] = bay_gio + 600
        return so

    @staticmethod
    def _goi_an_toan(f, *a):
        try:
            f(*a)
        except Exception as e:          # vd 409: khách / studio đã huỷ việc này
            log("  (trang: %s)" % e)


def doc_cau_hinh():
    p = os.path.join(GOC, "cau_hinh.json")
    try:
        with open(p, encoding="utf-8") as h:
            c = json.load(h)
        assert c.get("dia_chi") and c.get("khoa")
    except (OSError, ValueError, AssertionError):
        sys.exit("Thiếu cau_hinh.json: chép cau_hinh.mau.json thành cau_hinh.json, điền địa chỉ trang + khoá máy sửa.")
    if not c["khoa"].isascii() or " " in c["khoa"]:
        sys.exit("Khoá trong %s vẫn là chữ mẫu: dán khoá tạo trong trang quản lý > Cài đặt chung > Máy sửa, rồi lưu tệp." % p)
    return c


def main(a):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    gia = "--loop-gia" in a
    a = [x for x in a if x != "--loop-gia"]
    loop = LoopGia() if gia else LoopThat()
    if a[:1] == ["chep-lai"]:
        b = nhuong.ban()
        if b:
            sys.exit("Loop đang bận (%s): để lúc rảnh hãy chép." % b)
        print("đã chép", loop.chep(ep=True), "tệp")
        return 0
    cfg = doc_cau_hinh()
    trang = Trang(cfg["dia_chi"], cfg["khoa"])
    may = MaySua(trang, loop)
    if a[:1] == ["xem"]:
        print("Loop:", nhuong.ban() or "rảnh")
        print("Trang:", "tạm dừng" if trang.nhip("ranh")["tam_dung"] else "nối được")
        print("Phiên Loop đọc được:", may.nap_chi_muc())
        return 0
    if a[:1] == ["gop-y"]:
        print("đã ghi vào Loop:", may.gui_loop())
        return 0
    mot = a[:1] == ["mot"]
    ranh_tu, cu = None, None
    log("máy sửa bắt đầu (%s, %s)" % (PHIEN_BAN, loop.TEN))
    gop_y_luc = 0.0
    while True:
        if time.time() - gop_y_luc >= 30:             # yêu cầu mới -> "Góp ý khách" của Loop, không chờ Loop rảnh
            gop_y_luc = time.time()
            try:
                may.gui_loop()
            except Exception as e:
                log("góp ý -> Loop: %s" % e)
        try:
            b = "" if gia else nhuong.ban()
            tam_dung = trang.nhip("nhuong" if b else "ranh", b).get("tam_dung")
        except Exception as e:
            b, tam_dung = "không nối được trang: %s" % e, False
        if b != cu:
            log("chờ: " + b if b else "Loop rảnh, đếm giờ")
            cu = b
        if b or tam_dung:
            ranh_tu = None
            if mot and tam_dung:
                return 0
            time.sleep(30)
            continue
        ranh_tu = ranh_tu or time.time()
        if time.time() - ranh_tu < RANH:
            time.sleep(min(15, RANH))
            continue
        v = trang.nhan()
        if v:
            may.lam(v)
        if mot:
            return 0
        if not v:
            time.sleep(30)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("dừng")
