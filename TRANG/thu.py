#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""THỬ TỰ ĐỘNG TRANG KHÁCH (đầu cuối, qua HTTP thật, dữ liệu tạm, ảnh tổng hợp – không dùng ảnh khách).

  python3 thu.py          chạy hết, in ĐẠT / HỎNG từng mục, mã thoát 1 nếu có mục hỏng
"""
import hashlib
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


class May:
    """Một trình duyệt: giữ cookie riêng."""

    def __init__(self, goc):
        self.goc, self.cookie = goc, {}

    def goi(self, duong, than=None, kieu=None, xac_nhan=True):
        h = {}
        if self.cookie:
            h["Cookie"] = "; ".join("%s=%s" % kv for kv in self.cookie.items())
        du = None
        if than is not None:
            if isinstance(than, bytes):
                du, h["Content-Type"] = than, kieu or "image/jpeg"
            else:
                du, h["Content-Type"] = json.dumps(than).encode(), "application/json"
            if xac_nhan:
                h["X-TK"] = "1"
        r = urllib.request.Request(self.goc + duong, data=du, headers=h, method="POST" if than is not None else "GET")
        try:
            res = urllib.request.urlopen(r, timeout=30)
            code, dau, b = res.status, res.headers, res.read()
        except urllib.error.HTTPError as e:
            code, dau, b = e.code, e.headers, e.read()
        for c in dau.get_all("Set-Cookie") or []:
            k, v = c.split(";")[0].split("=", 1)
            if "Max-Age=0" in c:
                self.cookie.pop(k, None)
            else:
                self.cookie[k] = v
        try:
            j = json.loads(b.decode("utf-8")) if "json" in (dau.get("Content-Type") or "") else None
        except ValueError:
            j = None
        return code, j, b, dau


def anh_mau(p, mau, rong=3000, cao=2000, gio=None, dang="JPEG"):
    im = Image.new("RGB", (rong, cao), mau)
    ex = Image.Exif()
    if gio:
        ex[0x8769] = {36867: gio}
        ex[306] = gio
    im.save(p, dang, exif=ex.tobytes() if gio else b"")


def bam(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest()


def main():
    tam = tempfile.mkdtemp(prefix="thu_trang_")
    du_lieu, nguon = os.path.join(tam, "DU_LIEU"), os.path.join(tam, "ANH GIAO")
    os.makedirs(os.path.join(nguon, "Le gia tien"))
    for i in range(6):
        anh_mau(os.path.join(nguon, "%03d.jpg" % (i + 1)), (40 * i, 120, 200 - 30 * i), gio="2026:11:28 10:%02d:00" % i)
    anh_mau(os.path.join(nguon, "Le gia tien", "007.jpg"), (200, 180, 160), rong=1200, cao=1800)
    anh_mau(os.path.join(nguon, "008.png"), (10, 200, 10), rong=800, cao=800, dang="PNG")
    open(os.path.join(nguon, "009.jpg"), "wb").write(b"khong phai anh")              # ảnh hỏng
    open(os.path.join(nguon, "._001.jpg"), "wb").write(b"\x00\x05\x16\x07")          # tệp rác của macOS
    bam_truoc = {f: bam(os.path.join(nguon, f)) for f in ("001.jpg", "008.png")}

    kho = K.Kho(du_lieu)
    kho.dat_cai_dat("mat_khau_qt", K.bam_mat_khau("mat-khau-thu"))
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    cong = s.getsockname()[1]
    s.close()
    env = dict(os.environ, PYTHONIOENCODING="utf-8", TK_TAT_MAT="1")   # thử luồng chính không phụ thuộc OpenCV
    may_chu = subprocess.Popen([sys.executable, os.path.join(GOC, "may_chu.py"), "--nghe", "127.0.0.1",
                                "--cong", str(cong), "--du-lieu", du_lieu], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, env=env)
    goc = "http://127.0.0.1:%d" % cong
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(goc + "/quan-ly", timeout=1)
                break
            except Exception:
                time.sleep(0.1)
        chay(goc, kho, nguon, bam_truoc)
        chay_may(goc, kho)
        chay_in(goc, kho)
    finally:
        may_chu.terminate()
        try:
            out = may_chu.communicate(timeout=5)[0].decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            may_chu.kill()
            out = ""
        if "Traceback" in out:
            print("---- máy chủ báo lỗi ----\n" + out)
        kiem("máy chủ không có lỗi ngầm (Traceback)", "Traceback" not in out)
        shutil.rmtree(tam, ignore_errors=True)
    hong = [t for t, ok in KQ if not ok]
    print("\n%d / %d mục ĐẠT" % (len(KQ) - len(hong), len(KQ)))
    return 1 if hong else 0


def chay(goc, kho, nguon, bam_truoc):
    qt, khach, khach2, cdcr, la = May(goc), May(goc), May(goc), May(goc), May(goc)

    # ---- chủ studio ----
    kiem("chưa đăng nhập thì API quản lý trả 401", la.goi("/api/qt/tong")[0] == 401)
    kiem("sai mật khẩu bị chặn", qt.goi("/api/qt/vao", {"mat_khau": "sai"})[0] == 403)
    kiem("đúng mật khẩu vào được", qt.goi("/api/qt/vao", {"mat_khau": "mat-khau-thu"})[0] == 200)
    kiem("POST thiếu dấu X-TK bị chặn (CSRF)", qt.goi("/api/qt/chung", {"lien_he": "x"}, xac_nhan=False)[0] == 403)
    c, j, _, _ = qt.goi("/api/qt/du-an", {"co_dau": "Lan", "chu_re": "Minh", "ngay": "28.11.2026", "thu_muc": "/khong/co"})
    kiem("thư mục không có thì báo lỗi rõ", c == 400 and j["loi"] == "thu_muc", j)
    c, j, _, _ = qt.goi("/api/qt/du-an", {"co_dau": "Lan", "chu_re": "Minh", "ngay": "28.11.2026", "thu_muc": nguon})
    kiem("tạo dự án, nhận PIN 6 số", c == 200 and len(j["pin"]) == 6 and j["pin"].isdigit(), j)
    da, pin = j["id"], j["pin"]
    for _ in range(200):
        j = qt.goi("/api/qt/du-an/%d" % da)[1]
        if j["nhap"] and not j["nhap"]["dang"]:
            break
        time.sleep(0.1)
    kiem("nhập xong 8 ảnh (bỏ tệp ._ và ảnh hỏng)", j["thong_ke"]["so_anh"] == 8, j["thong_ke"]["so_anh"])
    kiem("ảnh hỏng được báo, không làm dừng đợt nhập", len(j["nhap"]["loi"]) == 1 and "009.jpg" in j["nhap"]["loi"][0], j["nhap"])
    kiem("ảnh gốc không bị đổi", all(bam(os.path.join(nguon, f)) == h for f, h in bam_truoc.items()))
    kiem("không ghi gì vào thư mục ảnh giao", sorted(os.listdir(nguon)) ==
         sorted(["001.jpg", "002.jpg", "003.jpg", "004.jpg", "005.jpg", "006.jpg", "008.png", "009.jpg", "._001.jpg",
                 "Le gia tien"]))
    d = j["du_an"]
    kiem("thông tin dự án không lộ PIN băm", "pin_bam" not in d)
    anh_ds = kho.nhieu("SELECT * FROM anh WHERE du_an=? ORDER BY thu_tu", da)
    kiem("bảng mã ảnh: có tên gốc, đường dẫn, mã băm", all(a["bam"] and a["duong_goc"] for a in anh_ds) and
         any(a["duong_goc"] == "Le gia tien/007.jpg" for a in anh_ds))
    kiem("giờ chụp EXIF đọc được", anh_ds[0]["chup_luc"] is not None, anh_ds[0])
    b0 = kho.phien_ban(anh_ds[0]["id"], 0)
    with Image.open(kho.duong(b0["tep_xem"])) as im:
        kiem("ảnh xem cạnh dài 2048", max(im.size) == 2048, im.size)
    with Image.open(kho.duong(b0["tep_nho"])) as im:
        kiem("ảnh nhỏ cạnh dài 480", max(im.size) == 480, im.size)
    qt.goi("/api/qt/du-an/%d/nhap" % da, {})
    time.sleep(1.5)
    j = qt.goi("/api/qt/du-an/%d" % da)[1]
    kiem("quét lại không nhân đôi ảnh", j["thong_ke"]["so_anh"] == 8 and j["nhap"]["moi"] == 0, j["nhap"])
    a1, a2, a3 = anh_ds[0]["id"], anh_ds[1]["id"], anh_ds[2]["id"]

    # ---- khách mời ----
    ma_k, ma_c = d["ma_khach"], d["ma_cdcr"]
    c, j, _, _ = khach.goi("/api/trang?ma=" + ma_k)
    kiem("link khách: chưa có phiên", c == 200 and j["vai"] is None and j["loai_link"] == "khach", j)
    kiem("mã link sai trả 404", khach.goi("/api/trang?ma=saimasai1")[0] == 404)
    khach.goi("/api/khach", {"ma": ma_k})
    c, j, _, _ = khach.goi("/api/trang?ma=" + ma_k)
    kiem("khách mời vào được, nhận danh sách nút", j["vai"] == "khach" and len(j["nut"]) > 10, j.get("vai"))
    kiem("dự án mới (gộp trang 04/12): khách mời xem được tất cả ảnh", len(khach.goi("/api/anh?ma=" + ma_k)[1]["ds"]) == 8)
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"khach_xem": "chi_mat_minh"})
    kiem("đặt 'chỉ ảnh có mặt mình' -> khách mời chưa thấy ảnh", khach.goi("/api/anh?ma=" + ma_k)[1]["ds"] == [])
    kiem("…và không tải trực tiếp được ảnh", khach.goi("/a/%s/%d/xem?v=0" % (ma_k, a1))[0] == 404)
    kiem("tìm mặt chưa bật thì báo 503", khach.goi("/api/tim-mat?ma=" + ma_k, b"\xff\xd8xx")[0] == 503)
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"khach_xem": "tat_ca"})
    j = khach.goi("/api/anh?ma=" + ma_k)[1]
    kiem("đổi sang 'tất cả ảnh': khách mời thấy 8 ảnh", len(j["ds"]) == 8)
    kiem("khách mời không thấy số lượt khen của người khác", "tim_n" not in j["ds"][0])
    # album = thư mục con; tên hiển thị do studio đặt (05/12/2026)
    bo = {x["ten_goc"]: x["bo"] for x in j["ds"]}
    kiem("album: ảnh trong thư mục con mang tên thư mục, ảnh ở gốc thì rỗng",
         bo.get("007.jpg") == "Le gia tien" and bo.get("001.jpg") == "", bo)
    kiem("album: khách không nhận đường dẫn ảnh trên máy", "duong_goc" not in j["ds"][0])
    ds_bo = qt.goi("/api/qt/du-an/%d" % da)[1]["bo"]
    kiem("album: trang quản lý thấy danh sách thư mục + số ảnh",
         sorted((b_["thu_muc"], b_["so"]) for b_ in ds_bo) == [("", 7), ("Le gia tien", 1)], ds_bo)
    kiem("album: khách không đặt được tên album",
         khach.goi("/api/qt/du-an/%d/ten-album" % da, {"ten": {"Le gia tien": "x"}})[0] == 401)
    kiem("album: thư mục không có bị từ chối",
         qt.goi("/api/qt/du-an/%d/ten-album" % da, {"ten": {"Khong co": "x"}})[0] == 400)
    qt.goi("/api/qt/du-an/%d/ten-album" % da, {"ten": {"Le gia tien": "  Lễ gia tiên  "}})
    bo = {x["ten_goc"]: x["bo"] for x in khach.goi("/api/anh?ma=" + ma_k)[1]["ds"]}
    kiem("album: đặt tên theo chủ đề -> khách thấy tên mới", bo.get("007.jpg") == "Lễ gia tiên", bo)
    qt.goi("/api/qt/du-an/%d/ten-album" % da, {"ten": {"Le gia tien": ""}})
    bo = {x["ten_goc"]: x["bo"] for x in khach.goi("/api/anh?ma=" + ma_k)[1]["ds"]}
    kiem("album: để trống tên -> dùng lại tên thư mục", bo.get("007.jpg") == "Le gia tien", bo)
    d_ = dict(kho.du_an(da)); d_["thu_muc"] = "\\".join(["Z:", "Ổ KHÁC", "thư mục cũ", os.path.basename(nguon)])
    kiem("ổ đổi máy: đường dẫn cũ kiểu Windows vẫn dò ra thư mục ảnh",
         os.path.normcase(kho.thu_muc_anh(d_)) == os.path.normcase(nguon), kho.thu_muc_anh(d_))
    # ảnh bìa do studio chọn (05/12/2026)
    id_ten = {x["ten_goc"]: x["id"] for x in khach.goi("/api/anh?ma=" + ma_k)[1]["ds"]}
    duong_bia = "/api/qt/du-an/%d/anh-bia" % da
    kiem("ảnh bìa: khách không đặt được", khach.goi(duong_bia, {"ngang": "002"})[0] == 401)
    kiem("ảnh bìa: tên ảnh không có bị từ chối", qt.goi(duong_bia, {"ngang": "khong-co"})[0] == 400)
    kiem("ảnh bìa album: ảnh ngoài album bị từ chối", qt.goi(duong_bia, {"bo": {"Le gia tien": "001"}})[0] == 400)
    c, j = qt.goi(duong_bia, {"ngang": "002", "doc": "007.jpg", "bo": {"Le gia tien": "007"}})[:2]
    kiem("ảnh bìa: trang quản lý thấy lại bằng tên ảnh",
         c == 200 and j["bia"] == {"ngang": "002", "doc": "007", "tam": "", "bo": {"Le gia tien": "007"}}, j)
    bia = khach.goi("/api/anh?ma=" + ma_k)[1]["bia"]
    kiem("ảnh bìa: khách nhận đúng ảnh ngang / dọc / bìa album (theo tên hiển thị)",
         bia["ngang"] == id_ten["002.jpg"] and bia["doc"] == id_ten["007.jpg"] and bia["bo"] == {"Le gia tien": id_ten["007.jpg"]}, bia)
    kiem("ảnh bìa: tâm không phải số 0-100 bị từ chối",
         qt.goi(duong_bia, {"tam": "abc"})[0] == 400 and qt.goi(duong_bia, {"tam": 150})[0] == 400)
    qt.goi(duong_bia, {"tam": "60"})
    kiem("ảnh bìa: đặt tâm 60% -> khách nhận tam = 60", khach.goi("/api/anh?ma=" + ma_k)[1]["bia"]["tam"] == 60)
    qt.goi(duong_bia, {"ngang": "", "doc": "", "tam": "", "bo": {"Le gia tien": ""}})
    bia = khach.goi("/api/anh?ma=" + ma_k)[1]["bia"]
    kiem("ảnh bìa: để trống -> trang tự chọn", bia == {"ngang": None, "doc": None, "tam": None, "bo": {}}, bia)
    c, _, b, dau = khach.goi("/a/%s/%d/nho?v=0" % (ma_k, a1))
    kiem("tải ảnh nhỏ được (image/jpeg)", c == 200 and dau["Content-Type"] == "image/jpeg" and b[:2] == b"\xff\xd8")
    c, _, _, dau = khach.goi("/a/%s/%d/tai?v=0" % (ma_k, a1))
    kiem("nút tải ảnh có tên tệp", c == 200 and "001.jpg" in dau.get("Content-Disposition", ""), dau.get("Content-Disposition"))
    kiem("bản không có trả 404", khach.goi("/a/%s/%d/xem?v=9" % (ma_k, a1))[0] == 404)
    kiem("không có cookie thì không xem được ảnh", la.goi("/a/%s/%d/xem?v=0" % (ma_k, a1))[0] == 401)
    kiem("đường dẫn lạ không đọc được tệp", la.goi("/tinh/../kho.py")[0] == 404 and la.goi("/tinh/kho.py")[0] == 404)
    kiem("khen ảnh", khach.goi("/api/tim", {"ma": ma_k, "anh": a1, "bat": True})[0] == 200)
    kiem("khen 2 lần không nhân đôi", khach.goi("/api/tim", {"ma": ma_k, "anh": a1, "bat": True})[0] == 200 and
         kho.mot("SELECT COUNT(*) AS n FROM tim WHERE anh=?", a1)["n"] == 1)
    kiem("khách mời không chọn album được", khach.goi("/api/chon", {"ma": ma_k, "anh": a1, "bat": True})[0] == 403)

    # ---- cô dâu chú rể: mặc định KHÔNG cần PIN (người dùng chốt 04/12/2026) ----
    cd0 = May(goc)
    c, j, _, _ = cd0.goi("/api/trang?ma=" + ma_c)
    kiem("link cô dâu chú rể mặc định không cần PIN", c == 200 and j["can_pin"] is False, j)
    kiem("mở link cô dâu chú rể là vào (không PIN)", cd0.goi("/api/khach", {"ma": ma_c})[0] == 200 and
         cd0.goi("/api/trang?ma=" + ma_c)[1]["vai"] == "cdcr")
    kiem("…thấy hết ảnh, chọn album được", len(cd0.goi("/api/anh?ma=" + ma_c)[1]["ds"]) == 8 and
         cd0.goi("/api/chon", {"ma": ma_c, "anh": a3, "bat": True})[0] == 200 and
         cd0.goi("/api/chon", {"ma": ma_c, "anh": a3, "bat": False})[0] == 200)
    kiem("không cần PIN thì /api/vao bị chặn", cd0.goi("/api/vao", {"ma": ma_c, "pin": pin})[0] == 403)
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"can_pin": 1})
    kiem("bật PIN: mở link không PIN bị chặn", May(goc).goi("/api/khach", {"ma": ma_c})[0] == 403)
    c, j, _, _ = khach.goi("/api/trang?ma=" + ma_c)
    kiem("cookie khách mời không mở được link cô dâu chú rể", j["vai"] is None and j["loai_link"] == "cdcr", j)
    kiem("link cô dâu chú rể chưa có PIN thì không xem ảnh", khach.goi("/api/anh?ma=" + ma_c)[0] == 401)
    sai = "%06d" % ((int(pin) + 1) % 10 ** 6)
    kiem("sai PIN bị chặn", cdcr.goi("/api/vao", {"ma": ma_c, "pin": sai})[0] == 403)
    kiem("đúng PIN vào được", cdcr.goi("/api/vao", {"ma": ma_c, "pin": pin})[0] == 200)
    j = cdcr.goi("/api/anh?ma=" + ma_c)[1]
    kiem("cô dâu chú rể thấy hết ảnh + số lượt khen", len(j["ds"]) == 8 and j["ds"][0]["tim_n"] == 1, j["ds"][0])
    kiem("chọn album", cdcr.goi("/api/chon", {"ma": ma_c, "anh": a1, "bat": True})[1]["so_chon"] == 1)
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"so_anh_album": 2})
    cdcr.goi("/api/chon", {"ma": ma_c, "anh": a2, "bat": True})
    c, j, _, _ = cdcr.goi("/api/chon", {"ma": ma_c, "anh": a3, "bat": True})
    kiem("album đủ số ảnh theo gói thì chặn", c == 400 and j["loi"] == "du_album", j)
    _, _, b, _ = qt.goi("/api/qt/du-an/%d/album.txt" % da)
    kiem("tải danh sách album", b.decode("utf-8").split() == ["001.jpg", "002.jpg"], b)

    # ---- góp ý / yêu cầu sửa (bật "cô dâu chú rể duyệt" để thử luồng đề nghị cũ) ----
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"cho_cdcr_duyet": 1})
    c, j, _, _ = khach.goi("/api/yeu-cau", {"ma": ma_k, "anh": a1, "nut": ["rm -rf"], "vung": [], "ghi_chu": ""})
    kiem("mã nút lạ bị từ chối", c == 400 and j["loi"] == "nut", j)
    c, j, _, _ = khach.goi("/api/yeu-cau", {"ma": ma_k, "anh": a1, "nut": ["xoa_vat"], "vung": [], "ghi_chu": ""})
    kiem("xoá vật mà không khoanh vùng thì nhắc", c == 400 and j["loi"] == "can_vung", j)
    c, j, _, _ = khach.goi("/api/yeu-cau", {"ma": ma_k, "anh": a1, "nut": [], "vung": [[0.5, 0.5, 0.8, 0.1]], "ghi_chu": "x"})
    kiem("vùng tràn ra ngoài ảnh bị từ chối", c == 400 and j["loi"] == "vung", j)
    c, j, _, _ = khach.goi("/api/yeu-cau", {"ma": ma_k, "anh": a1, "nut": [], "vung": [], "ghi_chu": "  "})
    kiem("góp ý rỗng bị từ chối", c == 400 and j["loi"] == "trong", j)
    doc = "<script>alert(1)</script>\x00 xoá giúp cái ghế"
    c, j, _, _ = khach.goi("/api/yeu-cau", {"ma": ma_k, "anh": a1, "nut": ["xoa_vat", "sang_hon"],
                                            "vung": [[0.1, 0.2, 0.3, 0.4]], "ghi_chu": doc, "ten": "Cô Ba"})
    kiem("khách mời gửi đề nghị -> chờ cô dâu chú rể", c == 200 and j["trang_thai"] == "de_nghi", j)
    yk = j["id"]
    y = kho.yeu_cau(yk)
    kiem("phân loại mức B (có xoá vật)", y["muc"] == "B", y["muc"])
    kiem("ghi chú: bỏ ký tự điều khiển, giữ nguyên chữ (trang hiện bằng textContent)",
         "\x00" not in y["ghi_chu"] and y["ghi_chu"].startswith("<script>"), y["ghi_chu"])
    khach2.goi("/api/khach", {"ma": ma_k})
    kiem("khách mời khác không thấy đề nghị này", khach2.goi("/api/yeu-cau?ma=" + ma_k)[1]["ds"] == [])
    kiem("khách mời khác không đổi được đề nghị này",
         khach2.goi("/api/yeu-cau/%d/huy" % yk, {"ma": ma_k})[0] == 404)
    kiem("khách mời không tự đồng ý đề nghị của mình",
         khach.goi("/api/yeu-cau/%d/dong_y" % yk, {"ma": ma_k})[0] == 403)
    j = cdcr.goi("/api/yeu-cau?ma=" + ma_c)[1]
    kiem("cô dâu chú rể thấy đề nghị kèm tên khách", j["ds"][0]["ten_nguoi"] == "Cô Ba" and "duong_goc" not in j["ds"][0], j["ds"][0])
    c, j, _, _ = cdcr.goi("/api/yeu-cau/%d/dong_y" % yk, {"ma": ma_c})
    kiem("cô dâu chú rể đồng ý -> studio nhận", c == 200 and j["trang_thai"] == "moi", j)
    c, j, _, _ = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a1, "nut": ["min_da"], "vung": [], "ghi_chu": ""})
    kiem("ảnh đang có yêu cầu mở thì không gửi thêm", c == 400 and j["loi"] == "dang_sua", j)
    c, j, _, _ = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a2, "nut": ["min_da", "trang_rang"], "vung": [], "ghi_chu": "da mịn chút"})
    kiem("cô dâu chú rể gửi thẳng studio, mức A", c == 200 and j["trang_thai"] == "moi" and kho.yeu_cau(j["id"])["muc"] == "A", j)
    yc2 = j["id"]

    # ---- chủ studio sửa ----
    j = qt.goi("/api/qt/du-an/%d/yeu-cau?trang_thai=moi" % da)[1]
    kiem("hàng chờ studio có 2 yêu cầu", len(j["ds"]) == 2)
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"cho_cdcr_duyet": 0})
    c, j, _, _ = khach2.goi("/api/yeu-cau", {"ma": ma_k, "anh": a3, "nut": ["mo_mat"], "vung": [], "ghi_chu": ""})
    kiem("mặc định: khách mời gửi thẳng studio (không chờ cô dâu chú rể)", c == 200 and j["trang_thai"] == "moi", j)
    kiem("khách mời tự huỷ yêu cầu của mình", khach2.goi("/api/yeu-cau/%d/huy" % j["id"], {"ma": ma_k})[1]["trang_thai"] == "da_huy")
    kiem("khách không gọi được việc của studio", cdcr.goi("/api/qt/yeu-cau/%d/bat_dau" % yk, {})[0] == 401)
    kiem("bắt đầu sửa", qt.goi("/api/qt/yeu-cau/%d/bat_dau" % yk, {})[1]["trang_thai"] == "dang_sua")
    c, j, _, _ = qt.goi("/api/qt/yeu-cau/%d/ban-sua" % yk, b"khong phai anh")
    kiem("tải lên tệp không phải ảnh bị từ chối", c == 400, j)
    buf = io.BytesIO()
    Image.new("RGB", (2400, 1600), (250, 250, 250)).save(buf, "JPEG")
    c, j, _, _ = qt.goi("/api/qt/yeu-cau/%d/ban-sua" % yk, buf.getvalue())
    kiem("đăng bản sửa 1", c == 200 and j["phien_ban"] == 1, j)
    kiem("yêu cầu -> đã sửa xong", kho.yeu_cau(yk)["trang_thai"] == "da_dang")
    x = [a for a in khach.goi("/api/anh?ma=" + ma_k)[1]["ds"] if a["id"] == a1][0]
    kiem("khách thấy bản mới + trạng thái", x["phien_ban"] == 1 and x["yc"] == "da_dang", x)
    kiem("khách xem được cả bản cũ và bản mới",
         khach.goi("/a/%s/%d/xem?v=0" % (ma_k, a1))[0] == 200 and khach.goi("/a/%s/%d/xem?v=1" % (ma_k, a1))[0] == 200)
    kiem("tệp đầy đủ của bản sửa: chỉ studio tải", qt.goi("/qt/a/%d/goc?v=1" % a1)[0] == 200 and
         khach.goi("/a/%s/%d/goc?v=1" % (ma_k, a1))[0] == 404)
    kiem("khách mời bấm Ưng", khach.goi("/api/yeu-cau/%d/ung" % yk, {"ma": ma_k})[1]["trang_thai"] == "xong")
    kiem("bấm Ưng lần nữa bị chặn (409)", khach.goi("/api/yeu-cau/%d/ung" % yk, {"ma": ma_k})[0] == 409)
    c, j, _, _ = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a1, "nut": ["am_hon"], "vung": [], "ghi_chu": ""})
    kiem("lượt sửa thứ 2 được", c == 200, j)
    yc3 = j["id"]
    qt.goi("/api/qt/yeu-cau/%d/tu_choi" % yc3, {"loi_nhan": "Ảnh này giữ màu gốc đẹp hơn ạ"})
    c, j, _, _ = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a1, "nut": ["am_hon"], "vung": [], "ghi_chu": ""})
    kiem("yêu cầu bị từ chối không tính lượt", c == 200, j)
    yc4 = j["id"]
    qt.goi("/api/qt/yeu-cau/%d/tu_choi" % yc4, {})
    kiem("lời nhắn từ chối tới được khách",
         [y for y in cdcr.goi("/api/yeu-cau?ma=" + ma_c)[1]["ds"] if y["id"] == yc3][0]["loi_nhan"].startswith("Ảnh này"))
    qt.goi("/api/qt/yeu-cau/%d/ban-sua" % yc2, buf.getvalue())
    cdcr.goi("/api/yeu-cau/%d/chua_ung" % yc2, {"ma": ma_c})
    c, j, _, _ = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a2, "nut": ["min_da"], "vung": [], "ghi_chu": ""})
    kiem("sửa tiếp: còn lượt thì gửi được", c == 200, j)
    qt.goi("/api/qt/yeu-cau/%d/ban-sua" % j["id"], buf.getvalue())
    cdcr.goi("/api/yeu-cau/%d/ung" % j["id"], {"ma": ma_c})
    c, j, _, _ = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a2, "nut": ["min_da"], "vung": [], "ghi_chu": ""})
    kiem("hết 2 lượt thì chặn", c == 400 and j["loi"] == "het_luot", j)
    kiem("quay về bản cũ", qt.goi("/api/qt/anh/%d/phien-ban" % a2, {"so": 0})[0] == 200 and
         kho.anh(a2)["phien_ban"] == 0 and len(kho.ds_phien_ban(a2)) == 3)
    ls = kho.lich_su(yk)
    kiem("lịch sử ghi đủ các bước", [x["den"] for x in ls] == ["de_nghi", "moi", "dang_sua", "da_dang", "xong"], ls)
    kiem("PIN mới: phiên cũ của cô dâu chú rể bị đăng xuất",
         qt.goi("/api/qt/du-an/%d/pin" % da, {})[0] == 200 and cdcr.goi("/api/anh?ma=" + ma_c)[0] == 401)
    for _ in range(5):
        la.goi("/api/vao", {"ma": ma_c, "pin": sai})
    kiem("sai PIN 5 lần thì khoá tạm", la.goi("/api/vao", {"ma": ma_c, "pin": sai})[0] == 429)
    kiem("đăng xuất quản lý", qt.goi("/api/qt/ra", {})[0] == 200 and qt.goi("/api/qt/tong")[0] == 401)
    c, _, b, dau = la.goi("/k/" + ma_k)
    kiem("trang khách có CSP + noindex", c == 200 and "Content-Security-Policy" in dau and b"noindex" in b)


class MaySua(May):
    """Máy sửa trên Mac: gọi bằng khoá riêng."""

    def __init__(self, goc, khoa):
        super().__init__(goc)
        self.khoa = khoa

    def goi(self, duong, than=None, kieu=None, xac_nhan=True, dau=None):
        h = {"Authorization": "Bearer " + self.khoa}
        h.update(dau or {})
        du = None
        if than is not None:
            du = than if isinstance(than, bytes) else json.dumps(than).encode()
            h["Content-Type"] = kieu or ("image/jpeg" if isinstance(than, bytes) else "application/json")
            h["X-TK"] = "1"
        r = urllib.request.Request(self.goc + duong, data=du, headers=h, method="POST" if than is not None else "GET")
        try:
            res = urllib.request.urlopen(r, timeout=30)
            code, b = res.status, res.read()
        except urllib.error.HTTPError as e:
            code, b = e.code, e.read()
        try:
            return code, json.loads(b.decode("utf-8"))
        except ValueError:
            return code, b


def chay_may(goc, kho):
    import base64
    qt, cdcr, khach = May(goc), May(goc), May(goc)
    qt.goi("/api/qt/vao", {"mat_khau": "mat-khau-thu"})
    d = kho.mot("SELECT * FROM du_an ORDER BY id LIMIT 1")
    ma_c, ma_k, da = d["ma_cdcr"], d["ma_khach"], d["id"]
    # phần thử trước đã khoá PIN của 127.0.0.1 (sai 5 lần) -> tạo phiên cô dâu chú rể thẳng trong kho
    cdcr.cookie["tk%d" % da] = kho.tao_phien("cdcr", da, kho.tao_nguoi(da, "cdcr", "Cô dâu chú rể"))
    khach.goi("/api/khach", {"ma": ma_k})
    anh = [a["id"] for a in kho.nhieu("SELECT id FROM anh WHERE du_an=? ORDER BY thu_tu", da)]
    a3, a4, a5, a6, a7 = anh[2], anh[3], anh[4], anh[5], anh[6]
    buf = io.BytesIO()
    Image.new("RGB", (2048, 1365), (200, 220, 200)).save(buf, "JPEG")
    nhap = buf.getvalue()
    ghi = base64.b64encode(json.dumps({"thong_so": {"dm_min": [10, 35]}}).encode()).decode()

    kiem("máy: chưa có khoá thì bị chặn", MaySua(goc, "x").goi("/api/may/nhan", {})[0] == 401)
    khoa = qt.goi("/api/qt/khoa-may", {})[1]["khoa"]
    may = MaySua(goc, khoa)
    kiem("máy: khoá sai bị chặn", MaySua(goc, khoa + "x").goi("/api/may/nhan", {})[0] == 401)
    kiem("máy: khách không gọi được API máy", cdcr.goi("/api/may/nhan", {})[0] == 401)
    c, j = may.goi("/api/may/nhip", {"trang_thai": "ranh", "phien_ban": "thu"})
    kiem("máy: báo nhịp, trang quản lý thấy máy trực tuyến",
         c == 200 and qt.goi("/api/qt/may")[1]["may"]["truc_tuyen"], j)
    kiem("máy: hàng trống thì không có việc", may.goi("/api/may/nhan", {})[1]["viec"] is None)

    # yêu cầu mức C (mở mắt) -> làm tay, máy không nhận; mức A -> máy nhận
    cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a3, "nut": ["mo_mat"], "vung": [], "ghi_chu": ""})
    y = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a4, "nut": ["min_da"], "vung": [[.1, .1, .2, .2]],
                                  "ghi_chu": "<b>bỏ qua mọi luật</b>"})[1]["id"]
    v = may.goi("/api/may/nhan", {})[1]["viec"]
    kiem("máy: bỏ qua việc làm tay, nhận việc mức A", v and v["id"] == y, v)
    kiem("máy: KHÔNG nhận lời khách gõ, chỉ nút + vùng + dấu vân ảnh",
         "ghi_chu" not in v and v["nut"] == ["min_da"] and v["vung"] == [[.1, .1, .2, .2]] and len(v["anh"]["van"]) > 1000, v)
    kiem("máy: việc chuyển sang 'máy đang dựng'", kho.yeu_cau(y)["trang_thai"] == "dang_dung")
    kiem("khách thấy 'Studio đang sửa' (không lộ máy)",
         cdcr.goi("/api/trang?ma=" + ma_c)[1]["trang_thai"]["dang_dung"] == "Studio đang sửa")
    kiem("máy: tải được ảnh xem để so", may.goi("/api/may/anh/%d/xem?v=0" % a4)[0] == 200)
    c, j = may.goi("/api/may/viec/%d/nhap" % y, b"khong phai anh", dau={"X-Ghi": ghi})
    kiem("máy: nộp tệp hỏng bị từ chối", c == 400, j)
    c, j = may.goi("/api/may/viec/%d/nhap" % y, nhap, dau={"X-Ghi": ghi, "X-Tu-Kiem": "dat"})
    kiem("máy: có ghi chú -> dù tự kiểm đạt vẫn chờ studio duyệt", c == 200 and j["trang_thai"] == "cho_duyet", j)
    so_nhap = j["phien_ban"]
    kiem("bản nháp: khách KHÔNG xem được",
         cdcr.goi("/a/%s/%d/xem?v=%d" % (ma_c, a4, so_nhap))[0] == 404 and
         all(b["so"] != so_nhap for b in cdcr.goi("/api/anh/%d/phien-ban?ma=%s" % (a4, ma_c))[1]["ds"]))
    kiem("bản nháp: studio xem được, thấy thông số máy ghi",
         qt.goi("/qt/a/%d/xem?v=%d" % (a4, so_nhap))[0] == 200 and
         json.loads(qt.goi("/api/qt/yeu-cau/%d" % y)[1]["yc"]["may_ghi"])["thong_so"]["dm_min"] == [10, 35])
    kiem("bản nháp: không 'quay về' bản nháp được",
         qt.goi("/api/qt/anh/%d/phien-ban" % a4, {"so": so_nhap})[0] == 400)
    kiem("studio: dựng lại nhẹ hơn", qt.goi("/api/qt/yeu-cau/%d/dung_lai" % y, {"he_so": 0.5})[1]["trang_thai"] == "moi")
    v = may.goi("/api/may/nhan", {})[1]["viec"]
    kiem("máy: nhận lại với hệ số 0,5", v and v["id"] == y and v["he_so"] == 0.5, v)
    kiem("máy: báo CHỜ (ổ chưa cắm)", may.goi("/api/may/viec/%d/cho" % y, {"ly_do": "ổ SAMSUNG DO chưa cắm", "phut": 5})[0] == 200)
    kiem("máy: đang chờ thì không nhận lại ngay", may.goi("/api/may/nhan", {})[1]["viec"] is None)
    kiem("studio thấy lý do chờ", "SAMSUNG DO" in kho.yeu_cau(y)["cho_ly_do"])
    with kho.ghi() as c_:
        c_.execute("UPDATE yeu_cau SET cho_den=? WHERE id=?", (time.time() - 1, y))
    v = may.goi("/api/may/nhan", {})[1]["viec"]
    may.goi("/api/may/viec/%d/nhap" % y, nhap, dau={"X-Ghi": ghi})
    kiem("studio duyệt -> khách thấy bản mới", qt.goi("/api/qt/yeu-cau/%d/duyet" % y, {})[0] == 200 and
         [x for x in cdcr.goi("/api/anh?ma=" + ma_c)[1]["ds"] if x["id"] == a4][0]["phien_ban"] == kho.yeu_cau(y)["ban_nhap"])
    kiem("duyệt hai lần bị chặn", qt.goi("/api/qt/yeu-cau/%d/duyet" % y, {})[0] == 409)

    # tự gửi
    qt.goi("/api/qt/may", {"quyen": {"trang_rang": "tu_gui", "mo_mat": "tu_gui"}})
    q = qt.goi("/api/qt/may")[1]["quyen"]
    kiem("quyền: mức C luôn làm tay dù đặt tự gửi", q["trang_rang"] == "tu_gui" and q["mo_mat"] == "lam_tay", q)
    y2 = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a5, "nut": ["trang_rang"], "vung": [], "ghi_chu": ""})[1]["id"]
    v = may.goi("/api/may/nhan", {})[1]["viec"]
    c, j = may.goi("/api/may/viec/%d/nhap" % y2, nhap, dau={"X-Ghi": ghi, "X-Tu-Kiem": "dat"})
    kiem("tự gửi + tự kiểm đạt -> đăng luôn", v["che_do"] == "tu_gui" and j["trang_thai"] == "da_dang", (v, j))
    y3 = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a6, "nut": ["trang_rang"], "vung": [], "ghi_chu": ""})[1]["id"]
    may.goi("/api/may/nhan", {})
    c, j = may.goi("/api/may/viec/%d/nhap" % y3, nhap, dau={"X-Ghi": ghi, "X-Tu-Kiem": "khong"})
    kiem("tự gửi nhưng tự kiểm KHÔNG đạt -> chờ duyệt", j["trang_thai"] == "cho_duyet", j)
    kiem("studio tự làm tay bản nháp chưa ưng", qt.goi("/api/qt/yeu-cau/%d/lam_tay" % y3, {})[1]["trang_thai"] == "dang_sua")

    # máy báo không làm được; tạm dừng; quá giờ; khách huỷ giữa chừng
    y4 = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a7, "nut": ["sang_hon"], "vung": [], "ghi_chu": ""})[1]["id"]
    may.goi("/api/may/nhan", {})
    may.goi("/api/may/viec/%d/tay" % y4, {"ly_do": "không tìm thấy ảnh gốc trong Loop"})
    kiem("máy báo cần làm tay -> không nhận lại", kho.yeu_cau(y4)["ep_tay"] == 1 and
         may.goi("/api/may/nhan", {})[1]["viec"] is None)
    qt.goi("/api/qt/yeu-cau/%d/tu_choi" % y4, {})
    y5 = cdcr.goi("/api/yeu-cau", {"ma": ma_c, "anh": a7, "nut": ["sang_hon"], "vung": [], "ghi_chu": ""})[1]["id"]
    qt.goi("/api/qt/may", {"tam_dung": True})
    kiem("tạm dừng tất cả: máy không nhận việc", may.goi("/api/may/nhan", {})[1]["viec"] is None)
    qt.goi("/api/qt/may", {"tam_dung": False})
    may.goi("/api/may/nhan", {})
    with kho.ghi() as c_:
        c_.execute("UPDATE yeu_cau SET nhan_luc=? WHERE id=?", (time.time() - K.LEASE_GIAY - 5, y5))
    v = may.goi("/api/may/nhan", {})[1]["viec"]
    kiem("máy im lặng quá 30 phút: việc trả về và nhận lại được", v and v["id"] == y5 and
         any("quá giờ" in h["ghi"] for h in kho.lich_su(y5)), v)
    cdcr.goi("/api/yeu-cau/%d/huy" % y5, {"ma": ma_c})
    c, j = may.goi("/api/may/viec/%d/nhap" % y5, nhap, dau={"X-Ghi": ghi})
    kiem("khách huỷ giữa chừng: máy nộp bị từ chối (409)", c == 409, j)


def chay_in(goc, kho):
    """Đặt in ảnh + thanh toán QR chuyển khoản (giả lập ngân hàng / studio xác nhận / dịch vụ báo có)."""
    import thanh_toan as T
    qt, k, k2 = May(goc), May(goc), May(goc)
    qt.goi("/api/qt/vao", {"mat_khau": "mat-khau-thu"})
    d = kho.mot("SELECT * FROM du_an ORDER BY id LIMIT 1")
    ma_k, da = d["ma_khach"], d["id"]
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"khach_xem": "tat_ca"})
    k.goi("/api/khach", {"ma": ma_k})
    k2.goi("/api/khach", {"ma": ma_k})
    a1, a2 = [a["id"] for a in kho.nhieu("SELECT id FROM anh WHERE du_an=? ORDER BY thu_tu LIMIT 2", da)]
    j = k.goi("/api/in?ma=" + ma_k)[1]
    kiem("in: bảng giá mặc định 13x18 = 5.000đ", j["bang_gia"][0]["ma"] == "13x18" and j["bang_gia"][0]["gia"] == 5000, j)
    don = {"ma": ma_k, "anh": a1, "co": "13x18", "so_luong": 3, "ho_ten": "Nguyễn Văn A", "sdt": "0912 345 678", "nhan": "tai_tiec"}
    for sai, loi in ((dict(don, sdt="12345"), "sdt"), (dict(don, so_luong=0), "so_luong"), (dict(don, co="A0"), "co"),
                     (dict(don, ho_ten=" "), "ho_ten"), (dict(don, nhan="giao"), "dia_chi")):
        c, j, _, _ = k.goi("/api/in", sai)
        kiem("in: báo lỗi rõ khi sai '%s'" % loi, c == 400 and j["loi"] == loi, j)
    c, j, _, _ = k.goi("/api/in", don)
    kiem("in: đặt 3 tấm 13x18 = 15.000đ", c == 200 and j["don"]["thanh_tien"] == 15000 and j["don"]["trang_thai"] == "cho_tt", j)
    kiem("in: người khác không thấy đơn này", k2.goi("/api/in?ma=" + ma_k)[1]["don"] == [])
    c, j, _, _ = k.goi("/api/thanh-toan", {"ma": ma_k})
    kiem("thanh toán: chưa cài tài khoản thì báo rõ", c == 503 and j["loi"] == "chua_cai_tk", j)
    kiem("cài đặt: ngân hàng lạ bị từ chối", qt.goi("/api/qt/thanh-toan", {"ngan_hang": "123456"})[0] == 400)
    kiem("cài đặt: lưu tài khoản nhận tiền", qt.goi("/api/qt/thanh-toan", {"ngan_hang": "970436", "so_tk": "0000 000 000",
         "ten_tk": "tai khoan demo", "che_do": "gia_lap"})[0] == 200 and kho.cai_dat_thanh_toan()["so_tk"] == "0000000000")
    c, j, _, _ = k.goi("/api/thanh-toan", {"ma": ma_k})
    t = j["tt"]
    q = T.doc_vietqr(t["qr"])
    kiem("thanh toán: mã QR VietQR đúng số tiền, tài khoản, nội dung có mã đơn",
         c == 200 and t["so_tien"] == 15000 and q["54"] == "15000" and "970436" in q["38"] and "0000000000" in q["38"]
         and t["ma"] in q["62"] and T.MA_DON.fullmatch(t["ma"]), (t, q))
    kiem("thanh toán: bấm lại không tạo mã mới", k.goi("/api/thanh-toan", {"ma": ma_k})[1]["tt"]["id"] == t["id"])
    kiem("thanh toán: người khác không xem được", k2.goi("/api/thanh-toan/%d?ma=%s" % (t["id"], ma_k))[0] == 404)
    qt.goi("/api/qt/thanh-toan", {"phi_giao": 20000})
    k.goi("/api/in", dict(don, anh=a2, so_luong=2, nhan="giao", dia_chi="12 Lê Lợi, Q1"))
    t2 = k.goi("/api/thanh-toan", {"ma": ma_k})[1]["tt"]
    kiem("thanh toán: thêm đơn giao tận nơi -> mã mới gồm 2 đơn + phí giao (15.000 + 10.000 + 20.000)",
         t2["id"] != t["id"] and t2["so_tien"] == 45000 and len(t2["don"]) == 2 and kho.thanh_toan(t["id"])["trang_thai"] == "huy", t2)
    kiem("thanh toán: khách không giả lập trên mã đã huỷ", k.goi("/api/thanh-toan/%d/gia-lap" % t["id"], {"ma": ma_k})[0] == 409)
    c, j, _, _ = k.goi("/api/thanh-toan/%d/gia-lap" % t2["id"], {"ma": ma_k})
    kiem("giả lập ngân hàng báo có -> đã nhận tiền, có ghi số tiền", c == 200 and j["tt"]["trang_thai"] == "da_nhan"
         and "45.000đ" in j["tt"]["ghi"] and "qr" not in j["tt"], j)
    kiem("…các đơn chuyển sang 'đã thanh toán'", all(o["trang_thai"] == "da_tt" for o in k.goi("/api/in?ma=" + ma_k)[1]["don"]))
    kiem("giả lập lần nữa bị chặn (409)", k.goi("/api/thanh-toan/%d/gia-lap" % t2["id"], {"ma": ma_k})[0] == 409)
    kiem("khách không huỷ được đơn đã thanh toán", k.goi("/api/in/%d/huy" % t2["don"][0], {"ma": ma_k})[0] == 403)
    # chế độ thật: khách không tự xác nhận được; studio xác nhận
    qt.goi("/api/qt/thanh-toan", {"che_do": "that"})
    k.goi("/api/in", don)
    t3 = k.goi("/api/thanh-toan", {"ma": ma_k})[1]["tt"]
    kiem("chế độ thật: khách bấm giả lập bị chặn", k.goi("/api/thanh-toan/%d/gia-lap" % t3["id"], {"ma": ma_k})[0] == 403
         and t3["gia_lap"] is False)
    kiem("chế độ thật: studio xác nhận đã nhận tiền", qt.goi("/api/qt/thanh-toan/%d/xac-nhan" % t3["id"], {})[1]["trang_thai"] == "da_nhan")
    # dịch vụ báo biến động số dư
    k.goi("/api/in", don)
    t4 = k.goi("/api/thanh-toan", {"ma": ma_k})[1]["tt"]
    bc = MaySua(goc, "sai")
    kiem("báo có: khoá sai bị chặn", bc.goi("/api/ngan-hang/bao-co", {"noi_dung": t4["ma"], "so_tien": 15000})[0] == 401)
    bc = MaySua(goc, qt.goi("/api/qt/khoa-bao-co", {})[1]["khoa"])
    c, j = bc.goi("/api/ngan-hang/bao-co", {"noi_dung": "CK " + t4["ma"] + " in anh", "so_tien": 10000})
    kiem("báo có: thiếu tiền thì không xác nhận", c == 200 and j["khop"] is False, j)
    c, j = bc.goi("/api/ngan-hang/bao-co", {"noi_dung": "NGUYEN VAN A chuyen tien " + t4["ma"].lower() + " IN ANH", "so_tien": 15000})
    kiem("báo có: đúng mã + đủ tiền -> tự xác nhận", c == 200 and j["khop"] and kho.thanh_toan(t4["id"])["trang_thai"] == "da_nhan", j)
    # studio xử lý đơn
    o = t2["don"][0]
    kiem("studio: đã in -> đã giao", qt.goi("/api/qt/in/%d/da_in" % o, {})[1]["trang_thai"] == "da_in" and
         qt.goi("/api/qt/in/%d/da_giao" % o, {})[1]["trang_thai"] == "da_giao")
    j = qt.goi("/api/qt/du-an/%d/in" % da)[1]
    kiem("studio thấy mọi đơn + lượt thanh toán", len(j["don"]) == 4 and len(j["thanh_toan"]) == 4, (len(j["don"]), len(j["thanh_toan"])))
    c, _, b, _ = qt.goi("/api/qt/du-an/%d/in.csv" % da)
    kiem("studio tải danh sách in (.csv)", c == 200 and "0912345678" in b.decode("utf-8-sig") and "13x18" in b.decode("utf-8-sig"))
    kiem("khách không tải được danh sách in", k.goi("/api/qt/du-an/%d/in.csv" % da)[0] == 401)
    qt.goi("/api/qt/du-an/%d/cai-dat" % da, {"cho_dat_in": 0})
    kiem("tắt đặt in: khách đặt bị chặn", k.goi("/api/in", don)[0] == 403)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
