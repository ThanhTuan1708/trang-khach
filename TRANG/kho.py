# -*- coding: utf-8 -*-
"""KHO DỮ LIỆU TRANG KHÁCH: một tệp SQLite + ảnh xem, gom trong MỘT thư mục (DU_LIEU).
Chuyển sang VPS: chép nguyên thư mục DU_LIEU.

Luật:
- Lời khách gõ là dữ liệu KHÔNG tin cậy: chỉ lưu sau khi kiểm (độ dài, mã nút có trong danh sách,
  toạ độ trong 0..1). Không bao giờ biến thành lệnh.
- PIN, mật khẩu chỉ lưu dạng băm. Phiên đăng nhập chỉ lưu dạng băm.
- Mỗi yêu cầu sửa có trạng thái; mỗi lần đổi trạng thái ghi vào lich_su (ai, lúc nào, từ đâu sang đâu)."""
import contextlib
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time

GOC = os.path.dirname(os.path.abspath(__file__))
DU_LIEU = os.path.abspath(os.environ.get("TK_DU_LIEU") or os.path.join(GOC, "..", "DU_LIEU"))

# Nút góp ý có sẵn: (mã, nhãn, mức). A = đổi thông số, B = bán tự động, C = thợ làm tay.
NUT = [
    ("sang_hon", "Sáng hơn", "A"),
    ("toi_bot", "Tối bớt", "A"),
    ("am_hon", "Ấm hơn", "A"),
    ("lanh_hon", "Lạnh hơn", "A"),
    ("mau_tuoi", "Màu tươi hơn", "A"),
    ("min_da", "Mịn da", "A"),
    ("da_hong", "Da hồng hào", "A"),
    ("mat_sang", "Mặt sáng hơn", "A"),
    ("quang_tham", "Bớt quầng thâm", "A"),
    ("mat_long_lanh", "Mắt sáng hơn", "A"),
    ("trang_rang", "Trắng răng", "A"),
    ("xoa_vat", "Xoá người / vật", "B"),
    ("thon_mat", "Thon mặt", "B"),
    ("mat_to", "Mắt to hơn", "B"),
    ("thon_nguoi", "Thon người", "B"),
    ("got_cam", "Gọt cằm", "B"),
    ("xoay_thang", "Xoay thẳng", "B"),
    ("cat_lai", "Cắt lại khung", "B"),
    ("mo_mat", "Mở mắt (đang nhắm)", "C"),
    ("ghep_mat", "Ghép mặt từ ảnh khác", "C"),
    ("khac", "Việc khác (ghi rõ)", "C"),
]
NHOM = {"A": "Màu & da", "B": "Dáng & bố cục", "C": "Cần thợ làm tay"}
CAN_VUNG = {"xoa_vat"}                      # nút bắt buộc khoanh vùng
MA_NUT = [m for m, _, _ in NUT]

TRANG_THAI = {
    "de_nghi": "Chờ cô dâu chú rể đồng ý",
    "moi": "Studio đã nhận",
    "dang_dung": "Máy đang dựng bản nháp",
    "cho_duyet": "Chờ studio duyệt bản nháp",
    "dang_sua": "Studio đang sửa",
    "da_dang": "Đã sửa xong, mời xem",
    "xong": "Đã ưng",
    "chua_ung": "Chưa ưng, đã gửi sửa tiếp",
    "tu_choi": "Không sửa",
    "da_huy": "Đã huỷ",
}
# Khách không cần biết máy hay người sửa: các bước bên trong studio đều hiện là "Studio đang sửa"
TRANG_THAI_KHACH = dict(TRANG_THAI, dang_dung="Studio đang sửa", cho_duyet="Studio đang sửa")
MO = ("moi", "dang_dung", "cho_duyet", "dang_sua", "da_dang")                 # yêu cầu còn mở trên một ảnh
TINH_LUOT = ("moi", "dang_dung", "cho_duyet", "dang_sua", "da_dang", "xong", "chua_ung")   # đã tính vào lượt sửa

# Quyền tự động theo từng nút (đổi được trong trang quản lý). Một yêu cầu lấy mức CHẶT nhất của các nút nó có.
#   tu_gui: máy dựng, tự kiểm đạt thì đăng luôn · cho_duyet: máy dựng, studio duyệt mới đăng · lam_tay: máy không làm
CHE_DO = ("tu_gui", "cho_duyet", "lam_tay")
QUYEN_MAC_DINH = {m: ("lam_tay" if c == "C" or m in ("xoay_thang",) else "cho_duyet") for m, _, c in NUT}   # xoay thẳng: máy không biết góc
LEASE_GIAY = 30 * 60          # máy nhận việc mà im lặng quá 30 phút: trả việc về hàng chờ
SUA_TAY_DUOC = ("moi", "dang_sua", "cho_duyet")    # studio tự tải bản sửa lên được ở các trạng thái này

# (trạng thái đang có, hành động) -> (trạng thái mới, ai được làm)
#   ai: "qt" chủ studio · "cdcr" cô dâu chú rể · "chu" người gửi yêu cầu (hoặc cô dâu chú rể)
CHUYEN = {
    ("de_nghi", "dong_y"): ("moi", {"cdcr"}),
    ("de_nghi", "tu_choi"): ("tu_choi", {"cdcr", "qt"}),
    ("de_nghi", "huy"): ("da_huy", {"chu"}),
    ("moi", "huy"): ("da_huy", {"chu"}),
    ("moi", "bat_dau"): ("dang_sua", {"qt"}),
    ("moi", "tu_choi"): ("tu_choi", {"qt"}),
    ("dang_dung", "huy"): ("da_huy", {"chu"}),
    ("dang_dung", "tu_choi"): ("tu_choi", {"qt"}),
    ("dang_dung", "bat_dau"): ("dang_sua", {"qt"}),
    ("cho_duyet", "lam_tay"): ("dang_sua", {"qt"}),
    ("cho_duyet", "tu_choi"): ("tu_choi", {"qt"}),
    ("dang_sua", "tu_choi"): ("tu_choi", {"qt"}),
    ("da_dang", "ung"): ("xong", {"chu"}),
    ("da_dang", "chua_ung"): ("chua_ung", {"chu"}),
}

CAI_DAT_DU_AN = {   # cài đặt đổi được của một dự án: (kiểu, kiểm)
    "khach_xem": (str, lambda v: v in ("tat_ca", "chi_mat_minh")),
    "khach_gop_y": (int, lambda v: v in (0, 1)),
    "so_anh_album": (int, lambda v: 0 <= v <= 5000),
    "luot_sua": (int, lambda v: 0 <= v <= 20),
    "co_dau": (str, lambda v: len(v) <= 60),
    "chu_re": (str, lambda v: len(v) <= 60),
    "ngay": (str, lambda v: len(v) <= 40),
    "loi_cam_on": (str, lambda v: len(v) <= 300),
    "can_pin": (int, lambda v: v in (0, 1)),            # 1 = link cô dâu chú rể phải nhập PIN (mặc định 0: không cần)
    "cho_cdcr_duyet": (int, lambda v: v in (0, 1)),     # 1 = yêu cầu sửa của khách mời chờ cô dâu chú rể đồng ý
    "cho_dat_in": (int, lambda v: v in (0, 1)),         # 1 = khách đặt in ảnh + thanh toán trên trang
}

# ---------- ĐƠN IN ẢNH + THANH TOÁN ----------
TT_DON = {"cho_tt": "Chờ thanh toán", "da_tt": "Đã thanh toán, chờ in", "da_in": "Đã in xong", "da_giao": "Đã giao", "huy": "Đã huỷ"}
CHUYEN_DON = {   # (đang, hành động) -> (mới, ai được làm: qt = studio, chu = người đặt)
    ("cho_tt", "huy"): ("huy", {"qt", "chu"}),
    ("da_tt", "da_in"): ("da_in", {"qt"}),
    ("da_tt", "huy"): ("huy", {"qt"}),
    ("da_in", "da_giao"): ("da_giao", {"qt"}),
}
NHAN_ANH = {"tai_tiec": "Nhận tại tiệc", "tai_studio": "Nhận tại studio", "giao": "Giao tận nơi"}
TT_THANH_TOAN = {"cho": "Chờ chuyển khoản", "da_nhan": "Đã nhận tiền", "huy": "Đã huỷ"}
BANG_GIA_IN_MAC_DINH = [{"ma": "13x18", "ten": "Ảnh 13x18 cm", "gia": 5000}]   # theo bảng giá Loop 10/2026
DT_VN = re.compile(r"(?:0|\+?84)(?:3|5|7|8|9)\d{8}")

SCHEMA = """
CREATE TABLE IF NOT EXISTS cai_dat (khoa TEXT PRIMARY KEY, gia_tri TEXT);
CREATE TABLE IF NOT EXISTS du_an (
  id INTEGER PRIMARY KEY,
  co_dau TEXT NOT NULL DEFAULT '', chu_re TEXT NOT NULL DEFAULT '', ngay TEXT NOT NULL DEFAULT '',
  loi_cam_on TEXT NOT NULL DEFAULT '',
  ma_khach TEXT UNIQUE NOT NULL, ma_cdcr TEXT UNIQUE NOT NULL, pin_bam TEXT,
  thu_muc TEXT NOT NULL DEFAULT '',
  khach_xem TEXT NOT NULL DEFAULT 'chi_mat_minh', khach_gop_y INTEGER NOT NULL DEFAULT 1,
  so_anh_album INTEGER NOT NULL DEFAULT 0, luot_sua INTEGER NOT NULL DEFAULT 2,
  tao_luc REAL NOT NULL);
CREATE TABLE IF NOT EXISTS anh (
  id INTEGER PRIMARY KEY, du_an INTEGER NOT NULL REFERENCES du_an(id),
  ma TEXT NOT NULL, ten_goc TEXT NOT NULL, duong_goc TEXT NOT NULL, bam TEXT NOT NULL,
  chup_luc REAL, thu_tu INTEGER NOT NULL DEFAULT 0, phien_ban INTEGER NOT NULL DEFAULT 0,
  UNIQUE (du_an, bam));
CREATE TABLE IF NOT EXISTS phien_ban (
  anh INTEGER NOT NULL REFERENCES anh(id), so INTEGER NOT NULL,
  tep_xem TEXT NOT NULL, tep_nho TEXT NOT NULL, tep_goc TEXT,
  rong INTEGER NOT NULL, cao INTEGER NOT NULL, tu_yeu_cau INTEGER, tao_luc REAL NOT NULL,
  PRIMARY KEY (anh, so));
CREATE TABLE IF NOT EXISTS nguoi (
  id INTEGER PRIMARY KEY, du_an INTEGER NOT NULL REFERENCES du_an(id), vai TEXT NOT NULL,
  ten TEXT NOT NULL DEFAULT '', tao_luc REAL NOT NULL);
CREATE TABLE IF NOT EXISTS phien (
  token_bam TEXT PRIMARY KEY, vai TEXT NOT NULL, du_an INTEGER, nguoi INTEGER, het_han REAL NOT NULL);
CREATE TABLE IF NOT EXISTS tim (
  anh INTEGER NOT NULL REFERENCES anh(id), nguoi INTEGER NOT NULL, luc REAL NOT NULL, PRIMARY KEY (anh, nguoi));
CREATE TABLE IF NOT EXISTS chon (
  anh INTEGER PRIMARY KEY REFERENCES anh(id), nguoi INTEGER, luc REAL NOT NULL);
CREATE TABLE IF NOT EXISTS thay_mat (
  nguoi INTEGER NOT NULL, anh INTEGER NOT NULL REFERENCES anh(id), diem REAL NOT NULL, PRIMARY KEY (nguoi, anh));
CREATE TABLE IF NOT EXISTS yeu_cau (
  id INTEGER PRIMARY KEY, du_an INTEGER NOT NULL REFERENCES du_an(id), anh INTEGER NOT NULL REFERENCES anh(id),
  nguoi INTEGER NOT NULL, vai TEXT NOT NULL, phien_ban_goc INTEGER NOT NULL,
  nut TEXT NOT NULL, vung TEXT NOT NULL, ghi_chu TEXT NOT NULL, muc TEXT NOT NULL,
  trang_thai TEXT NOT NULL, loi_nhan TEXT NOT NULL DEFAULT '', phien_ban_moi INTEGER,
  tao_luc REAL NOT NULL, cap_nhat REAL NOT NULL);
CREATE TABLE IF NOT EXISTS lich_su (
  id INTEGER PRIMARY KEY, yeu_cau INTEGER NOT NULL, luc REAL NOT NULL, ai TEXT NOT NULL,
  tu TEXT, den TEXT NOT NULL, ghi TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS don_in (
  id INTEGER PRIMARY KEY, du_an INTEGER NOT NULL REFERENCES du_an(id), anh INTEGER NOT NULL REFERENCES anh(id),
  nguoi INTEGER NOT NULL, co TEXT NOT NULL, ten_co TEXT NOT NULL, so_luong INTEGER NOT NULL, don_gia INTEGER NOT NULL,
  thanh_tien INTEGER NOT NULL, ho_ten TEXT NOT NULL, sdt TEXT NOT NULL, nhan TEXT NOT NULL, dia_chi TEXT NOT NULL DEFAULT '',
  ghi_chu TEXT NOT NULL DEFAULT '', yeu_cau INTEGER, trang_thai TEXT NOT NULL, thanh_toan INTEGER,
  tao_luc REAL NOT NULL, cap_nhat REAL NOT NULL);
CREATE TABLE IF NOT EXISTS thanh_toan (
  id INTEGER PRIMARY KEY, du_an INTEGER NOT NULL REFERENCES du_an(id), nguoi INTEGER NOT NULL, ma TEXT UNIQUE NOT NULL,
  so_tien INTEGER NOT NULL, don TEXT NOT NULL, trang_thai TEXT NOT NULL, ngan_hang TEXT NOT NULL DEFAULT '',
  so_tk TEXT NOT NULL DEFAULT '', xac_nhan_boi TEXT NOT NULL DEFAULT '', ghi TEXT NOT NULL DEFAULT '',
  tao_luc REAL NOT NULL, xac_nhan_luc REAL);
CREATE INDEX IF NOT EXISTS don_in_du_an ON don_in(du_an, trang_thai);
CREATE INDEX IF NOT EXISTS anh_du_an ON anh(du_an, thu_tu);
CREATE INDEX IF NOT EXISTS yc_du_an ON yeu_cau(du_an, trang_thai);
CREATE INDEX IF NOT EXISTS yc_anh ON yeu_cau(anh);
"""
# Cột thêm sau (dữ liệu cũ tự nâng cấp khi mở): (bảng, cột, kiểu)
COT_THEM = [
    ("anh", "van", "TEXT"),                                   # dấu vân 32x32 xám của ảnh giao (máy Mac ghép với RAW)
    ("anh", "may_anh", "TEXT NOT NULL DEFAULT ''"),           # tên máy ảnh trong EXIF (ghép với RAW)
    ("phien_ban", "cong_khai", "INTEGER NOT NULL DEFAULT 1"), # 0 = bản nháp của máy, khách chưa thấy
    ("phien_ban", "nguon", "TEXT NOT NULL DEFAULT ''"),       # giao | may | tay
    ("yeu_cau", "ban_nhap", "INTEGER"),
    ("yeu_cau", "he_so", "REAL NOT NULL DEFAULT 1"),          # studio bảo dựng lại nhẹ / mạnh hơn
    ("yeu_cau", "nhan_luc", "REAL"),
    ("yeu_cau", "cho_den", "REAL"),                           # máy báo CHỜ: không nhận lại trước lúc này
    ("yeu_cau", "cho_ly_do", "TEXT NOT NULL DEFAULT ''"),
    ("yeu_cau", "ep_tay", "INTEGER NOT NULL DEFAULT 0"),      # máy báo không làm được -> chỉ làm tay
    ("yeu_cau", "may_ghi", "TEXT NOT NULL DEFAULT ''"),       # máy ghi: thông số đã đổi, tự kiểm (JSON)
    ("yeu_cau", "loop_gui", "REAL"),                          # lúc máy Mac đã ghi yêu cầu vào "Góp ý khách" của Loop
    ("du_an", "can_pin", "INTEGER NOT NULL DEFAULT 0"),       # 04/12/2026: gộp trang, mặc định KHÔNG cần PIN
    ("du_an", "cho_cdcr_duyet", "INTEGER NOT NULL DEFAULT 0"),
    ("du_an", "cho_dat_in", "INTEGER NOT NULL DEFAULT 1"),
]


class Loi(Exception):
    """Lỗi nghiệp vụ: mã máy đọc + lời nhắn tiếng Việt cho người dùng."""

    def __init__(self, ma, loi_nhan, http=400):
        super().__init__(loi_nhan)
        self.ma, self.loi_nhan, self.http = ma, loi_nhan, http


def bam_mat_khau(s, muoi=None):
    muoi = muoi or secrets.token_hex(16)
    return "pbkdf2$%s$%s" % (muoi, hashlib.pbkdf2_hmac("sha256", s.encode("utf-8"), muoi.encode(), 200000).hex())


def dung_mat_khau(s, bam):
    try:
        _, muoi, _ = bam.split("$")
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(bam_mat_khau(s, muoi), bam)


def bam_token(t):
    return hashlib.sha256(t.encode()).hexdigest()


def thu_muc_bo(duong_goc):
    """'26 MAY  2/DSC0001.jpg' -> '26 MAY 2' (thư mục con gần ảnh nhất, gộp khoảng trắng); ảnh ở thư mục gốc -> ''."""
    p = str(duong_goc).replace("\\", "/").rsplit("/", 1)
    return " ".join(p[0].split("/")[-1].split()) if len(p) > 1 else ""


def sach_chu(s, toi_da):
    """Chữ khách gõ: bỏ ký tự điều khiển (giữ xuống dòng), cắt độ dài."""
    if s is None:
        return ""
    if not isinstance(s, str):
        raise Loi("chu", "Nội dung không hợp lệ.")
    return re.sub(r"[\x00-\x09\x0b-\x1f\x7f]", "", s).strip()[:toi_da]


def kiem_gop_y(nut, vung, ghi_chu):
    """Kiểm góp ý của khách. Trả (nút, vùng, ghi chú, mức A/B/C) đã làm sạch, hoặc Loi."""
    if not isinstance(nut, list) or len(nut) > len(NUT) or any(x not in MA_NUT for x in nut if isinstance(x, str)) \
            or not all(isinstance(x, str) for x in nut):
        raise Loi("nut", "Nút góp ý không hợp lệ.")
    nut = sorted(set(nut), key=MA_NUT.index)
    if not isinstance(vung, list) or len(vung) > 6:
        raise Loi("vung", "Tối đa 6 vùng khoanh.")
    sach = []
    for v in vung:
        if not (isinstance(v, list) and len(v) == 4 and
                all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)):
            raise Loi("vung", "Vùng khoanh không hợp lệ.")
        x, y, w, h = (float(t) for t in v)
        if not (0 <= x <= 1 and 0 <= y <= 1 and 0.005 <= w <= 1 and 0.005 <= h <= 1
                and x + w <= 1.001 and y + h <= 1.001):
            raise Loi("vung", "Vùng khoanh không hợp lệ.")
        sach.append([round(x, 4), round(y, 4), round(w, 4), round(h, 4)])
    ghi_chu = sach_chu(ghi_chu, 500)
    if not nut and not ghi_chu:
        raise Loi("trong", "Bạn chọn ít nhất một nút hoặc ghi vài chữ nhé.")
    if "khac" in nut and not ghi_chu:
        raise Loi("can_ghi_chu", "Bạn ghi rõ việc cần sửa giúp studio nhé.")
    if CAN_VUNG & set(nut) and not sach:
        raise Loi("can_vung", "Bạn khoanh vào người / vật cần xoá trên ảnh nhé.")
    muc = max([m for c, _, m in NUT if c in nut] or ["C"])     # chỉ có chữ, không nút: coi là mơ hồ -> làm tay
    return nut, sach, ghi_chu, muc


class Kho:
    def __init__(self, thu_muc=None):
        self.thu_muc = os.path.abspath(thu_muc or DU_LIEU)
        os.makedirs(self.thu_muc, exist_ok=True)
        self.tep = os.path.join(self.thu_muc, "trang_khach.sqlite3")
        self._tl = threading.local()
        self.khoa = threading.RLock()
        with self.khoa:
            c = self.c()
            c.executescript(SCHEMA)
            for bang, cot, kieu in COT_THEM:
                if cot not in [r[1] for r in c.execute("PRAGMA table_info(%s)" % bang)]:
                    c.execute("ALTER TABLE %s ADD COLUMN %s %s" % (bang, cot, kieu))

    # ---------- kết nối ----------
    def c(self):
        c = getattr(self._tl, "c", None)
        if c is None:
            c = sqlite3.connect(self.tep, timeout=30, isolation_level=None, check_same_thread=False)
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("PRAGMA busy_timeout=30000")
            try:
                c.execute("PRAGMA journal_mode=WAL")
            except sqlite3.DatabaseError:
                pass
            self._tl.c = c
        return c

    @contextlib.contextmanager
    def ghi(self):
        """Một giao dịch ghi: xong hết thì lưu, lỗi giữa chừng thì không lưu gì."""
        with self.khoa:
            c = self.c()
            c.execute("BEGIN IMMEDIATE")
            try:
                yield c
            except BaseException:
                c.execute("ROLLBACK")
                raise
            c.execute("COMMIT")

    def mot(self, sql, *a):
        r = self.c().execute(sql, a).fetchone()
        return dict(r) if r else None

    def nhieu(self, sql, *a):
        return [dict(r) for r in self.c().execute(sql, a).fetchall()]

    def duong(self, tuong_doi):
        """Đường dẫn tệp trong DU_LIEU (lưu tương đối để chép thư mục đi chỗ khác vẫn chạy)."""
        return os.path.join(self.thu_muc, *tuong_doi.split("/"))

    # ---------- cài đặt chung ----------
    def lay_cai_dat(self, khoa, mac_dinh=None):
        r = self.mot("SELECT gia_tri FROM cai_dat WHERE khoa=?", khoa)
        return r["gia_tri"] if r else mac_dinh

    def dat_cai_dat(self, khoa, gia_tri):
        with self.ghi() as c:
            c.execute("INSERT INTO cai_dat(khoa, gia_tri) VALUES(?, ?) "
                      "ON CONFLICT(khoa) DO UPDATE SET gia_tri=excluded.gia_tri", (khoa, gia_tri))

    # ---------- phiên đăng nhập ----------
    def tao_phien(self, vai, du_an=None, nguoi=None, ngay=30):
        t = secrets.token_urlsafe(32)
        with self.ghi() as c:
            c.execute("DELETE FROM phien WHERE het_han < ?", (time.time(),))
            c.execute("INSERT INTO phien VALUES(?, ?, ?, ?, ?)",
                      (bam_token(t), vai, du_an, nguoi, time.time() + ngay * 86400))
        return t

    def phien(self, t):
        if not t or len(t) > 100:
            return None
        return self.mot("SELECT * FROM phien WHERE token_bam=? AND het_han > ?", bam_token(t), time.time())

    def xoa_phien(self, t):
        with self.ghi() as c:
            c.execute("DELETE FROM phien WHERE token_bam=?", (bam_token(t),))

    # ---------- dự án ----------
    def thu_muc_anh(self, d):
        """Thư mục ảnh của dự án. Ổ cắm sang máy khác (ổ E: trên Windows <-> /Volumes/... trên Mac) thì dò lại:
        lấy phần đuôi đường dẫn đã lưu, ghép lần lượt với thư mục TRANG KHACH và các thư mục cha của nó (tới gốc ổ)."""
        tm = d["thu_muc"] or ""
        if os.path.isdir(tm):
            return tm
        phan = [x for x in re.split(r"[\\/]+", tm) if x and not x.endswith(":")]
        goc, cha = [], os.path.dirname(self.thu_muc)
        while True:
            goc.append(cha)
            tren = os.path.dirname(cha)
            if tren == cha:
                break
            cha = tren
        for i in range(len(phan)):                   # đuôi dài nhất trước: khó nhầm sang thư mục cùng tên
            for g in goc:
                thu = os.path.join(g, *phan[i:])
                if os.path.isdir(thu):
                    return thu
        return tm

    def tao_du_an(self, co_dau, chu_re, ngay, thu_muc):
        pin = "%06d" % secrets.randbelow(10 ** 6)
        with self.ghi() as c:
            cur = c.execute(
                # 04/12/2026 người dùng chốt: cô dâu chú rể + khách mời chung MỘT trang, không cần PIN, ai cũng xem hết ảnh
                "INSERT INTO du_an(co_dau, chu_re, ngay, ma_khach, ma_cdcr, pin_bam, thu_muc, tao_luc, khach_xem) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, 'tat_ca')",
                (sach_chu(co_dau, 60), sach_chu(chu_re, 60), sach_chu(ngay, 40), secrets.token_urlsafe(9),
                 secrets.token_urlsafe(12), bam_mat_khau(pin), thu_muc, time.time()))
        return cur.lastrowid, pin

    def doi_pin(self, du_an):
        pin = "%06d" % secrets.randbelow(10 ** 6)
        with self.ghi() as c:
            c.execute("UPDATE du_an SET pin_bam=? WHERE id=?", (bam_mat_khau(pin), du_an))
            c.execute("DELETE FROM phien WHERE du_an=? AND vai='cdcr'", (du_an,))   # PIN mới: đăng nhập lại
        return pin

    def du_an(self, du_an):
        return self.mot("SELECT * FROM du_an WHERE id=?", du_an)

    def du_an_theo_ma(self, ma):
        """Mã trong link -> (dự án, loại link 'khach' | 'cdcr')."""
        if not ma or len(ma) > 40:
            return None, None
        d = self.mot("SELECT * FROM du_an WHERE ma_khach=? OR ma_cdcr=?", ma, ma)
        if not d:
            return None, None
        return d, ("cdcr" if hmac.compare_digest(d["ma_cdcr"], ma) else "khach")

    def ds_du_an(self):
        return self.nhieu(
            "SELECT d.id, d.co_dau, d.chu_re, d.ngay, d.tao_luc, "
            "(SELECT COUNT(*) FROM anh a WHERE a.du_an=d.id) AS so_anh, "
            "(SELECT COUNT(*) FROM yeu_cau y WHERE y.du_an=d.id AND y.trang_thai IN ('moi','dang_sua')) AS cho_sua, "
            "(SELECT COUNT(*) FROM chon h JOIN anh a ON a.id=h.anh WHERE a.du_an=d.id) AS so_chon "
            "FROM du_an d ORDER BY d.id DESC")

    def doi_cai_dat_du_an(self, du_an, moi):
        sach = {}
        for k, v in (moi or {}).items():
            if k not in CAI_DAT_DU_AN:
                raise Loi("cai_dat", "Không có cài đặt " + str(k)[:30])
            kieu, kiem = CAI_DAT_DU_AN[k]
            try:
                v = sach_chu(v, 300) if kieu is str else int(v)
            except (TypeError, ValueError):
                raise Loi("cai_dat", "Giá trị không hợp lệ: " + k)
            if not kiem(v):
                raise Loi("cai_dat", "Giá trị không hợp lệ: " + k)
            sach[k] = v
        if sach:
            with self.ghi() as c:
                c.execute("UPDATE du_an SET " + ", ".join(k + "=?" for k in sach) + " WHERE id=?",
                          list(sach.values()) + [du_an])

    # ---------- người (khách mời theo thiết bị / cô dâu chú rể) ----------
    def tao_nguoi(self, du_an, vai, ten=""):
        with self.ghi() as c:
            return c.execute("INSERT INTO nguoi(du_an, vai, ten, tao_luc) VALUES(?, ?, ?, ?)",
                             (du_an, vai, sach_chu(ten, 40), time.time())).lastrowid

    def dat_ten(self, nguoi, ten):
        with self.ghi() as c:
            c.execute("UPDATE nguoi SET ten=? WHERE id=?", (sach_chu(ten, 40), nguoi))

    # ---------- ảnh ----------
    def them_anh(self, du_an, ma, ten_goc, duong_goc, bam, chup_luc, thu_tu, ban0, van=None, may_anh=""):
        """ban0 = dict(tep_xem, tep_nho, rong, cao). Trả id ảnh, hoặc None nếu ảnh này (cùng nội dung) đã có."""
        with self.ghi() as c:
            if c.execute("SELECT 1 FROM anh WHERE du_an=? AND bam=?", (du_an, bam)).fetchone():
                return None
            i = c.execute("INSERT INTO anh(du_an, ma, ten_goc, duong_goc, bam, chup_luc, thu_tu, van, may_anh) "
                          "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          (du_an, ma, ten_goc, duong_goc, bam, chup_luc, thu_tu, van, may_anh or "")).lastrowid
            c.execute("INSERT INTO phien_ban(anh, so, tep_xem, tep_nho, tep_goc, rong, cao, tao_luc, nguon) "
                      "VALUES(?, 0, ?, ?, NULL, ?, ?, ?, 'giao')",
                      (i, ban0["tep_xem"], ban0["tep_nho"], ban0["rong"], ban0["cao"], time.time()))
            return i

    def dat_van(self, anh_id, van):
        with self.ghi() as c:
            c.execute("UPDATE anh SET van=? WHERE id=?", (van, anh_id))

    def id_xem_duoc(self, d, phien):
        """Tập id ảnh người này được xem (None = mọi ảnh của dự án)."""
        if phien["vai"] == "khach" and d["khach_xem"] == "chi_mat_minh":
            return {r["anh"] for r in self.nhieu("SELECT anh FROM thay_mat WHERE nguoi=?", phien["nguoi"])}
        return None

    def da_co_bam(self, du_an):
        return {r["bam"] for r in self.nhieu("SELECT bam FROM anh WHERE du_an=?", du_an)}

    def anh(self, anh_id):
        return self.mot("SELECT * FROM anh WHERE id=?", anh_id)

    def phien_ban(self, anh_id, so=None):
        if so is None:
            return self.mot("SELECT p.* FROM phien_ban p JOIN anh a ON a.id=p.anh AND a.phien_ban=p.so "
                            "WHERE p.anh=?", anh_id)
        return self.mot("SELECT * FROM phien_ban WHERE anh=? AND so=?", anh_id, so)

    def ds_phien_ban(self, anh_id, chi_cong_khai=True):
        return self.nhieu("SELECT so, rong, cao, tu_yeu_cau, tao_luc, cong_khai, nguon FROM phien_ban WHERE anh=?"
                          + (" AND cong_khai=1" if chi_cong_khai else "") + " ORDER BY so", anh_id)

    def dat_phien_ban(self, anh_id, so):
        """Chủ studio chọn bản đang hiện (quay về bản cũ). Không xoá bản nào."""
        b = self.phien_ban(anh_id, so)
        if not b:
            raise Loi("phien_ban", "Không có bản này.")
        if not b["cong_khai"]:
            raise Loi("phien_ban", "Bản này là bản nháp chưa duyệt. Duyệt ở yêu cầu sửa của nó.")
        with self.ghi() as c:
            c.execute("UPDATE anh SET phien_ban=? WHERE id=?", (so, anh_id))

    def xem_duoc(self, d, anh_id, phien):
        """Người của phiên này có được xem ảnh này không (chỉ chặn ở phía máy chủ mới chắc)."""
        a = self.anh(anh_id)
        if not a or a["du_an"] != d["id"]:
            return None
        if phien["vai"] == "khach" and d["khach_xem"] == "chi_mat_minh" and not self.mot(
                "SELECT 1 FROM thay_mat WHERE nguoi=? AND anh=?", phien["nguoi"], anh_id):
            return None
        return a

    def ds_anh(self, d, phien):
        vai, nguoi = phien["vai"], phien["nguoi"]
        loc = ""
        if vai == "khach" and d["khach_xem"] == "chi_mat_minh":
            loc = " AND a.id IN (SELECT anh FROM thay_mat WHERE nguoi=%d)" % int(nguoi)
        ds = self.nhieu(
            "SELECT a.id, a.ma, a.ten_goc, a.duong_goc, a.chup_luc, a.phien_ban, p.rong, p.cao, "
            "(SELECT COUNT(*) FROM tim t WHERE t.anh=a.id) AS tim_n, "
            "EXISTS(SELECT 1 FROM tim t WHERE t.anh=a.id AND t.nguoi=?) AS tim_toi, "
            "EXISTS(SELECT 1 FROM chon h WHERE h.anh=a.id) AS chon "
            "FROM anh a JOIN phien_ban p ON p.anh=a.id AND p.so=a.phien_ban "
            "WHERE a.du_an=?" + loc + " ORDER BY a.thu_tu, a.id", nguoi, d["id"])
        # trạng thái yêu cầu mới nhất trên mỗi ảnh (khách mời: của mình; cô dâu chú rể: mọi yêu cầu)
        sql = "SELECT anh, trang_thai FROM yeu_cau WHERE du_an=?"
        a = [d["id"]]
        if vai == "khach":
            sql += " AND nguoi=?"
            a.append(nguoi)
        yc = {}
        for r in self.nhieu(sql + " ORDER BY id", *a):
            yc[r["anh"]] = r["trang_thai"]
        ten_bo = self.ten_bo(d["id"])
        for x in ds:
            x["tim_toi"], x["chon"] = bool(x["tim_toi"]), bool(x["chon"])
            x["yc"] = yc.get(x["id"])
            # album = thư mục con chứa ảnh, hiện bằng tên studio đặt (nếu có). Không gửi đường dẫn ra ngoài.
            tm = thu_muc_bo(x.pop("duong_goc"))
            x["bo"] = ten_bo.get(tm) or tm
            if vai == "khach":
                x.pop("tim_n")                      # khách mời chỉ thấy lời khen của mình
        return ds

    # ---------- album = thư mục con của thư mục ảnh; tên hiển thị do studio đặt ----------
    def ten_bo(self, du_an):
        try:
            v = json.loads(self.lay_cai_dat("ten_bo_%d" % int(du_an), "{}") or "{}")
            return v if isinstance(v, dict) else {}
        except ValueError:
            return {}

    def ds_bo(self, du_an):
        """[{thu_muc, ten, so}] theo thứ tự ảnh: cho trang quản lý đặt tên album."""
        ten, dem, thu = self.ten_bo(du_an), {}, []
        for r in self.nhieu("SELECT duong_goc FROM anh WHERE du_an=? ORDER BY thu_tu, id", du_an):
            tm = thu_muc_bo(r["duong_goc"])
            if tm not in dem:
                dem[tm] = 0
                thu.append(tm)
            dem[tm] += 1
        return [{"thu_muc": tm, "ten": ten.get(tm, ""), "so": dem[tm]} for tm in thu]

    def dat_ten_bo(self, du_an, moi):
        if not isinstance(moi, dict):
            raise Loi("ten_bo", "Dữ liệu tên album không đúng.")
        co = {b["thu_muc"] for b in self.ds_bo(du_an)}
        ten = self.ten_bo(du_an)
        for tm, t in moi.items():
            if tm not in co:
                raise Loi("ten_bo", "Không có album (thư mục) này: %s" % str(tm)[:60])
            t = sach_chu(t, 60)
            if t:
                ten[tm] = t
            else:
                ten.pop(tm, None)                     # để trống = dùng lại tên thư mục
        self.dat_cai_dat("ten_bo_%d" % int(du_an), json.dumps(ten, ensure_ascii=False))
        return ten

    # ---------- ảnh bìa: studio chọn (ảnh cô dâu chú rể đẹp nhất); không chọn thì trang tự chọn ----------
    def anh_bia(self, du_an):
        try:
            v = json.loads(self.lay_cai_dat("anh_bia_%d" % int(du_an), "{}") or "{}")
        except ValueError:
            v = {}
        if not isinstance(v, dict):
            v = {}
        v.setdefault("bo", {})
        return v

    def anh_theo_ten(self, du_an, ten, thu_muc=None):
        """Tên ảnh như trang khách hiện (vd DSC05449, có/không đuôi) -> id ảnh. thu_muc: chỉ tìm trong album đó."""
        ten = str(ten or "").strip().lower()
        ds = [r for r in self.nhieu("SELECT id, ten_goc, duong_goc FROM anh WHERE du_an=?", du_an)
              if ten in (r["ten_goc"].lower(), os.path.splitext(r["ten_goc"])[0].lower())
              and (thu_muc is None or thu_muc_bo(r["duong_goc"]) == thu_muc)]
        if not ds:
            raise Loi("anh_bia", "Không thấy ảnh “%s”%s." % (ten[:60], " trong album này" if thu_muc is not None else ""))
        if len(ds) > 1:
            raise Loi("anh_bia", "Có %d ảnh cùng tên “%s”: đặt ảnh bìa trong ô của từng album." % (len(ds), ten[:60]))
        return ds[0]["id"]

    def dat_anh_bia(self, du_an, b):
        """b = {"ngang": tên ảnh, "doc": tên ảnh, "bo": {thư mục: tên ảnh}}; để trống = trang tự chọn."""
        if not isinstance(b, dict) or not isinstance(b.get("bo", {}), dict):
            raise Loi("anh_bia", "Dữ liệu ảnh bìa không đúng.")
        v = self.anh_bia(du_an)
        if "tam" in b:                                # tâm ngang của ảnh bìa (0-100 %): giữ cô dâu chú rể giữa khung khi điện thoại cắt ảnh
            t = str(b["tam"] if b["tam"] is not None else "").strip().rstrip("%")
            if t == "":
                v.pop("tam", None)
            else:
                try:
                    t = int(float(t))
                except ValueError:
                    raise Loi("anh_bia", "Tâm ảnh bìa là số từ 0 đến 100.")
                if not 0 <= t <= 100:
                    raise Loi("anh_bia", "Tâm ảnh bìa là số từ 0 đến 100.")
                v["tam"] = t
        for k in ("ngang", "doc"):
            if k in b:
                t = str(b[k] or "").strip()
                if t:
                    v[k] = self.anh_theo_ten(du_an, t)
                else:
                    v.pop(k, None)
        co = {x["thu_muc"] for x in self.ds_bo(du_an)}
        for tm, t in (b.get("bo") or {}).items():
            if tm not in co:
                raise Loi("anh_bia", "Không có album (thư mục) này: %s" % str(tm)[:60])
            t = str(t or "").strip()
            if t:
                v["bo"][tm] = self.anh_theo_ten(du_an, t, tm)
            else:
                v["bo"].pop(tm, None)
        self.dat_cai_dat("anh_bia_%d" % int(du_an), json.dumps(v))
        return v

    def bia_quan_ly(self, du_an):
        """Ảnh bìa đang đặt, bằng tên ảnh (cho ô nhập ở trang quản lý)."""
        v = self.anh_bia(du_an)
        ten = {r["id"]: os.path.splitext(r["ten_goc"])[0]
               for r in self.nhieu("SELECT id, ten_goc FROM anh WHERE du_an=?", du_an)}
        return {"ngang": ten.get(v.get("ngang"), ""), "doc": ten.get(v.get("doc"), ""), "tam": v.get("tam", ""),
                "bo": {tm: ten.get(i, "") for tm, i in v["bo"].items()}}

    def bia_khach(self, du_an):
        """Cho trang khách: id ảnh bìa; ảnh bìa album theo TÊN HIỂN THỊ của album."""
        v, ten = self.anh_bia(du_an), self.ten_bo(du_an)
        return {"ngang": v.get("ngang"), "doc": v.get("doc"), "tam": v.get("tam"),
                "bo": {(ten.get(tm) or tm): i for tm, i in v["bo"].items()}}

    # ---------- khen, chọn album ----------
    def dat_tim(self, anh_id, nguoi, bat):
        with self.ghi() as c:
            if bat:
                c.execute("INSERT OR IGNORE INTO tim VALUES(?, ?, ?)", (anh_id, nguoi, time.time()))
            else:
                c.execute("DELETE FROM tim WHERE anh=? AND nguoi=?", (anh_id, nguoi))

    def dat_chon(self, d, anh_id, nguoi, bat):
        with self.ghi() as c:
            if not bat:
                c.execute("DELETE FROM chon WHERE anh=?", (anh_id,))
                return
            if c.execute("SELECT 1 FROM chon WHERE anh=?", (anh_id,)).fetchone():
                return
            if d["so_anh_album"]:
                n = c.execute("SELECT COUNT(*) FROM chon h JOIN anh a ON a.id=h.anh WHERE a.du_an=?",
                              (d["id"],)).fetchone()[0]
                if n >= d["so_anh_album"]:
                    raise Loi("du_album", "Album đã đủ %d ảnh theo gói. Bỏ chọn bớt ảnh khác để chọn ảnh này nhé."
                              % d["so_anh_album"])
            c.execute("INSERT INTO chon VALUES(?, ?, ?)", (anh_id, nguoi, time.time()))

    # ---------- tìm mặt: ảnh khách mời được xem ----------
    def ghi_thay_mat(self, nguoi, ket_qua):
        with self.ghi() as c:
            c.executemany("INSERT INTO thay_mat VALUES(?, ?, ?) ON CONFLICT(nguoi, anh) DO UPDATE SET "
                          "diem=max(diem, excluded.diem)", [(nguoi, a, s) for a, s in ket_qua])

    # ---------- yêu cầu sửa ----------
    def _ghi_lich_su(self, c, yc, ai, tu, den, ghi=""):
        c.execute("INSERT INTO lich_su(yeu_cau, luc, ai, tu, den, ghi) VALUES(?, ?, ?, ?, ?, ?)",
                  (yc, time.time(), ai, tu, den, ghi))

    def _kiem_luot(self, c, d, anh_id):
        if c.execute("SELECT 1 FROM yeu_cau WHERE anh=? AND trang_thai IN (%s)" % ",".join("?" * len(MO)),
                     (anh_id,) + MO).fetchone():
            raise Loi("dang_sua", "Ảnh này đang có yêu cầu sửa. Chờ bản sửa xong rồi bấm “Sửa tiếp” nhé.")
        if d["luot_sua"]:
            n = c.execute("SELECT COUNT(*) FROM yeu_cau WHERE anh=? AND trang_thai IN (%s)"
                          % ",".join("?" * len(TINH_LUOT)), (anh_id,) + TINH_LUOT).fetchone()[0]
            if n >= d["luot_sua"]:
                raise Loi("het_luot", "Ảnh này đã dùng hết %d lượt sửa. Bạn nhắn studio nếu cần thêm nhé."
                          % d["luot_sua"])

    def luot_con(self, d, anh_id):
        if not d["luot_sua"]:
            return None
        n = self.mot("SELECT COUNT(*) AS n FROM yeu_cau WHERE anh=? AND trang_thai IN (%s)"
                     % ",".join("?" * len(TINH_LUOT)), anh_id, *TINH_LUOT)["n"]
        return max(0, d["luot_sua"] - n)

    def tao_yeu_cau(self, d, a, phien, nut, vung, ghi_chu):
        vai = phien["vai"]
        if vai == "khach" and not d["khach_gop_y"]:
            raise Loi("khong_cho", "Trang này chưa nhận đề nghị sửa từ khách mời.", 403)
        nut, vung, ghi_chu, muc = kiem_gop_y(nut, vung, ghi_chu)
        # mặc định ai gửi cũng vào thẳng hàng chờ studio; bật "cho_cdcr_duyet" thì khách mời chỉ được đề nghị
        de_nghi = vai == "khach" and d.get("cho_cdcr_duyet")
        tt = "de_nghi" if de_nghi else "moi"
        bay_gio = time.time()
        with self.ghi() as c:
            if vai == "khach":
                n = c.execute("SELECT COUNT(*) FROM yeu_cau WHERE nguoi=? AND tao_luc > ?",
                              (phien["nguoi"], bay_gio - 3600)).fetchone()[0]
                if n >= 20:
                    raise Loi("nhieu_qua", "Bạn gửi nhiều yêu cầu quá, nghỉ một lát rồi gửi tiếp nhé.", 429)
            if not de_nghi:
                self._kiem_luot(c, d, a["id"])
            i = c.execute(
                "INSERT INTO yeu_cau(du_an, anh, nguoi, vai, phien_ban_goc, nut, vung, ghi_chu, muc, trang_thai, "
                "tao_luc, cap_nhat) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (d["id"], a["id"], phien["nguoi"], vai, a["phien_ban"], json.dumps(nut), json.dumps(vung),
                 ghi_chu, muc, tt, bay_gio, bay_gio)).lastrowid
            self._ghi_lich_su(c, i, vai, None, tt)
        return i

    def yeu_cau(self, yc_id):
        r = self.mot("SELECT y.*, n.ten AS ten_nguoi, a.ma AS ma_anh, a.ten_goc, a.duong_goc, a.phien_ban AS ban_hien "
                     "FROM yeu_cau y JOIN anh a ON a.id=y.anh LEFT JOIN nguoi n ON n.id=y.nguoi WHERE y.id=?", yc_id)
        if r:
            r["nut"], r["vung"] = json.loads(r["nut"]), json.loads(r["vung"])
        return r

    def ds_yeu_cau(self, du_an, nguoi=None, trang_thai=None):
        sql = ("SELECT y.*, n.ten AS ten_nguoi, a.ma AS ma_anh, a.ten_goc, a.duong_goc, a.phien_ban AS ban_hien "
               "FROM yeu_cau y JOIN anh a ON a.id=y.anh LEFT JOIN nguoi n ON n.id=y.nguoi WHERE y.du_an=?")
        a = [du_an]
        if nguoi is not None:
            sql += " AND y.nguoi=?"
            a.append(nguoi)
        if trang_thai:
            sql += " AND y.trang_thai=?"
            a.append(trang_thai)
        ds = self.nhieu(sql + " ORDER BY y.cap_nhat DESC, y.id DESC", *a)
        for r in ds:
            r["nut"], r["vung"] = json.loads(r["nut"]), json.loads(r["vung"])
        return ds

    def lich_su(self, yc_id):
        return self.nhieu("SELECT luc, ai, tu, den, ghi FROM lich_su WHERE yeu_cau=? ORDER BY id", yc_id)

    def doi_trang_thai(self, yc_id, hanh_dong, vai, nguoi=None, loi_nhan=""):
        """vai: 'qt' | 'cdcr' | 'khach'. Kiểm quyền theo bảng CHUYEN; người gửi = 'chu'."""
        loi_nhan = sach_chu(loi_nhan, 300)
        with self.ghi() as c:
            y = c.execute("SELECT * FROM yeu_cau WHERE id=?", (yc_id,)).fetchone()
            if not y:
                raise Loi("khong_co", "Không có yêu cầu này.", 404)
            buoc = CHUYEN.get((y["trang_thai"], hanh_dong))
            if not buoc:
                raise Loi("khong_doi", "Yêu cầu đang ở trạng thái “%s”, không làm được việc này."
                          % TRANG_THAI.get(y["trang_thai"], y["trang_thai"]), 409)
            den, ai_duoc = buoc
            la_chu = vai == "cdcr" or (nguoi is not None and nguoi == y["nguoi"])
            if not (vai in ai_duoc or ("chu" in ai_duoc and la_chu)):
                raise Loi("khong_quyen", "Bạn không có quyền làm việc này.", 403)
            if hanh_dong == "dong_y":
                d = dict(c.execute("SELECT * FROM du_an WHERE id=?", (y["du_an"],)).fetchone())
                self._kiem_luot(c, d, y["anh"])
            c.execute("UPDATE yeu_cau SET trang_thai=?, loi_nhan=CASE WHEN ?<>'' THEN ? ELSE loi_nhan END, "
                      "cap_nhat=? WHERE id=?", (den, loi_nhan, loi_nhan, time.time(), yc_id))
            self._ghi_lich_su(c, yc_id, vai, y["trang_thai"], den, loi_nhan)
        return den

    def dang_ban_sua(self, yc_id, ban):
        """Chủ studio đăng bản đã sửa: thêm phiên bản mới cho ảnh, ảnh hiện bản mới, yêu cầu -> da_dang.
        ban = dict(tep_xem, tep_nho, tep_goc, rong, cao, so)."""
        with self.ghi() as c:
            y = c.execute("SELECT * FROM yeu_cau WHERE id=?", (yc_id,)).fetchone()
            if not y or y["trang_thai"] not in SUA_TAY_DUOC:
                raise Loi("khong_doi", "Yêu cầu này không còn chờ sửa.", 409)
            c.execute("INSERT INTO phien_ban(anh, so, tep_xem, tep_nho, tep_goc, rong, cao, tu_yeu_cau, tao_luc, nguon) "
                      "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, 'tay')",
                      (y["anh"], ban["so"], ban["tep_xem"], ban["tep_nho"], ban["tep_goc"], ban["rong"], ban["cao"],
                       yc_id, time.time()))
            c.execute("UPDATE anh SET phien_ban=? WHERE id=?", (ban["so"], y["anh"]))
            c.execute("UPDATE yeu_cau SET trang_thai='da_dang', phien_ban_moi=?, cap_nhat=? WHERE id=?",
                      (ban["so"], time.time(), yc_id))
            self._ghi_lich_su(c, yc_id, "qt", y["trang_thai"], "da_dang", "bản %d" % ban["so"])

    def so_ban_tiep(self, anh_id):
        return self.mot("SELECT COALESCE(MAX(so), 0) + 1 AS n FROM phien_ban WHERE anh=?", anh_id)["n"]

    # ---------- máy sửa (chạy trên Mac, tự gọi ra lấy việc) ----------
    def quyen(self):
        q = dict(QUYEN_MAC_DINH)
        try:
            q.update({k: v for k, v in json.loads(self.lay_cai_dat("quyen_nut", "{}")).items()
                      if k in q and v in CHE_DO})
        except ValueError:
            pass
        return q

    def dat_quyen(self, moi):
        if not isinstance(moi, dict) or any(k not in QUYEN_MAC_DINH or v not in CHE_DO for k, v in moi.items()):
            raise Loi("quyen", "Quyền không hợp lệ.")
        q = self.quyen()
        q.update(moi)
        for m, _, c in NUT:                     # việc mức C (mở mắt, ghép mặt, việc khác) luôn làm tay
            if c == "C":
                q[m] = "lam_tay"
        self.dat_cai_dat("quyen_nut", json.dumps(q))

    def che_do(self, y, quyen=None):
        """Mức tự động của một yêu cầu = mức CHẶT nhất trong các nút; có lời ghi chú thì ít nhất phải chờ duyệt
        (máy không đọc lời khách); máy đã báo không làm được thì làm tay."""
        if y["ep_tay"]:
            return "lam_tay"
        nut = y["nut"] if isinstance(y["nut"], list) else json.loads(y["nut"])
        if not nut:
            return "lam_tay"
        q = quyen or self.quyen()
        m = max((CHE_DO.index(q.get(n, "lam_tay")) for n in nut))
        if y["ghi_chu"]:
            m = max(m, CHE_DO.index("cho_duyet"))
        return CHE_DO[m]

    def nhan_viec(self):
        """Máy nhận MỘT việc: yêu cầu 'moi' cũ nhất mà máy làm được. Không có thì None."""
        bay_gio = time.time()
        if self.lay_cai_dat("tam_dung", "0") == "1":
            return None
        q = self.quyen()
        with self.ghi() as c:
            for y in c.execute("SELECT id, trang_thai FROM yeu_cau WHERE trang_thai='dang_dung' AND nhan_luc < ?",
                               (bay_gio - LEASE_GIAY,)).fetchall():
                c.execute("UPDATE yeu_cau SET trang_thai='moi', cho_ly_do=?, cap_nhat=? WHERE id=?",
                          ("Máy sửa im lặng quá lâu, trả việc về hàng chờ", bay_gio, y["id"]))
                self._ghi_lich_su(c, y["id"], "may", "dang_dung", "moi", "quá giờ")
            for y in c.execute("SELECT * FROM yeu_cau WHERE trang_thai='moi' AND (cho_den IS NULL OR cho_den < ?) "
                               "ORDER BY tao_luc, id", (bay_gio,)).fetchall():
                y = dict(y)
                cd = self.che_do(y, q)
                if cd == "lam_tay":
                    continue
                c.execute("UPDATE yeu_cau SET trang_thai='dang_dung', nhan_luc=?, cho_ly_do='', cap_nhat=? WHERE id=?",
                          (bay_gio, bay_gio, y["id"]))
                self._ghi_lich_su(c, y["id"], "may", "moi", "dang_dung")
                a = dict(c.execute("SELECT * FROM anh WHERE id=?", (y["anh"],)).fetchone())
                b = dict(c.execute("SELECT * FROM phien_ban WHERE anh=? AND so=?", (a["id"], y["phien_ban_goc"])).fetchone())
                d = c.execute("SELECT thu_muc FROM du_an WHERE id=?", (y["du_an"],)).fetchone()
                # KHÔNG gửi lời khách gõ (ghi_chu) cho máy: máy chỉ làm theo nút + vùng (dữ liệu đã kiểm, có giới hạn)
                return {"id": y["id"], "du_an": y["du_an"], "thu_muc": d["thu_muc"], "nut": json.loads(y["nut"]),
                        "vung": json.loads(y["vung"]), "muc": y["muc"], "he_so": y["he_so"], "che_do": cd,
                        "phien_ban_goc": y["phien_ban_goc"], "nguon_ban_goc": b["nguon"] or "giao",
                        "anh": {k: a[k] for k in ("id", "ma", "ten_goc", "duong_goc", "chup_luc", "van", "may_anh")},
                        "rong": b["rong"], "cao": b["cao"]}
        return None

    def ds_chua_gui_loop(self, toi_da=50):
        """Yêu cầu studio đã nhận mà máy Mac chưa ghi vào "Góp ý khách" của Loop (cũ nhất trước)."""
        ds = self.nhieu("SELECT y.id, y.du_an, y.nut, y.vung, y.ghi_chu, y.vai, y.he_so, y.tao_luc, "
                        "a.id AS anh_id, a.ten_goc, a.van FROM yeu_cau y JOIN anh a ON a.id=y.anh "
                        "WHERE y.loop_gui IS NULL AND y.trang_thai IN (%s) ORDER BY y.tao_luc, y.id LIMIT ?"
                        % ",".join("?" * len(TINH_LUOT)), *TINH_LUOT, int(toi_da))
        for r in ds:
            r["nut"], r["so_vung"] = json.loads(r["nut"]), len(json.loads(r["vung"]))
            del r["vung"]
        return ds

    def da_gui_loop(self, yc_id):
        with self.ghi() as c:
            c.execute("UPDATE yeu_cau SET loop_gui=? WHERE id=? AND loop_gui IS NULL", (time.time(), yc_id))

    def _viec_may(self, c, yc_id):
        y = c.execute("SELECT * FROM yeu_cau WHERE id=?", (yc_id,)).fetchone()
        if not y:
            raise Loi("khong_co", "Không có việc này.", 404)
        if y["trang_thai"] != "dang_dung":
            raise Loi("khong_doi", "Việc này không còn giao cho máy (studio hoặc khách đã đổi).", 409)
        return dict(y)

    def nop_ban_nhap(self, yc_id, ban, ghi, dat_tu_kiem):
        """Máy nộp bản nháp. tu_gui + tự kiểm đạt -> đăng luôn; còn lại -> chờ studio duyệt."""
        with self.ghi() as c:
            y = self._viec_may(c, yc_id)
            c.execute("INSERT INTO phien_ban(anh, so, tep_xem, tep_nho, tep_goc, rong, cao, tu_yeu_cau, tao_luc, "
                      "cong_khai, nguon) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'may')",
                      (y["anh"], ban["so"], ban["tep_xem"], ban["tep_nho"], ban["tep_goc"], ban["rong"], ban["cao"],
                       yc_id, time.time()))
            c.execute("UPDATE yeu_cau SET trang_thai='cho_duyet', ban_nhap=?, may_ghi=?, cap_nhat=? WHERE id=?",
                      (ban["so"], json.dumps(ghi, ensure_ascii=False)[:20000], time.time(), yc_id))
            self._ghi_lich_su(c, yc_id, "may", "dang_dung", "cho_duyet", "bản nháp %d" % ban["so"])
            y["ep_tay"] = 0
            if dat_tu_kiem and self.che_do(y) == "tu_gui":
                self._dang_nhap(c, yc_id, ban["so"], "may", "tự gửi (tự kiểm đạt)")
                return "da_dang"
        return "cho_duyet"

    def _dang_nhap(self, c, yc_id, so, ai, ghi=""):
        y = c.execute("SELECT * FROM yeu_cau WHERE id=?", (yc_id,)).fetchone()
        c.execute("UPDATE phien_ban SET cong_khai=1 WHERE anh=? AND so=?", (y["anh"], so))
        c.execute("UPDATE anh SET phien_ban=? WHERE id=?", (so, y["anh"]))
        c.execute("UPDATE yeu_cau SET trang_thai='da_dang', phien_ban_moi=?, cap_nhat=? WHERE id=?", (so, time.time(), yc_id))
        self._ghi_lich_su(c, yc_id, ai, y["trang_thai"], "da_dang", (ghi + " · bản %d" % so).strip(" ·"))

    def bao_cho(self, yc_id, ly_do, phut):
        """Máy chưa làm được lúc này (ổ chưa cắm, Loop bận...): trả việc về hàng chờ, tự thử lại sau."""
        with self.ghi() as c:
            self._viec_may(c, yc_id)
            phut = min(max(int(phut), 1), 24 * 60)
            ly_do = sach_chu(ly_do, 200) or "máy chưa làm được"
            c.execute("UPDATE yeu_cau SET trang_thai='moi', cho_den=?, cho_ly_do=?, cap_nhat=? WHERE id=?",
                      (time.time() + phut * 60, "CHỜ: " + ly_do, time.time(), yc_id))
            self._ghi_lich_su(c, yc_id, "may", "dang_dung", "moi", "chờ %d phút: %s" % (phut, ly_do))

    def bao_lam_tay(self, yc_id, ly_do):
        """Máy không làm được việc này (không tìm thấy ảnh gốc, yêu cầu ngoài khả năng): để studio làm tay."""
        with self.ghi() as c:
            self._viec_may(c, yc_id)
            ly_do = sach_chu(ly_do, 200) or "máy không làm được"
            c.execute("UPDATE yeu_cau SET trang_thai='moi', ep_tay=1, cho_ly_do=?, cap_nhat=? WHERE id=?",
                      ("Cần làm tay: " + ly_do, time.time(), yc_id))
            self._ghi_lich_su(c, yc_id, "may", "dang_dung", "moi", "cần làm tay: " + ly_do)

    def duyet(self, yc_id):
        with self.ghi() as c:
            y = c.execute("SELECT * FROM yeu_cau WHERE id=?", (yc_id,)).fetchone()
            if not y or y["trang_thai"] != "cho_duyet" or y["ban_nhap"] is None:
                raise Loi("khong_doi", "Yêu cầu này không có bản nháp chờ duyệt.", 409)
            self._dang_nhap(c, yc_id, y["ban_nhap"], "qt", "studio duyệt")

    def dung_lai(self, yc_id, he_so):
        """Studio bảo máy dựng lại (nhẹ / mạnh hơn). Bản nháp cũ giữ lại, khách không thấy."""
        try:
            he_so = float(he_so)
        except (TypeError, ValueError):
            raise Loi("he_so", "Mức không hợp lệ.")
        if not 0.2 <= he_so <= 3:
            raise Loi("he_so", "Mức phải trong khoảng 0,2 – 3.")
        with self.ghi() as c:
            y = c.execute("SELECT * FROM yeu_cau WHERE id=?", (yc_id,)).fetchone()
            if not y or y["trang_thai"] != "cho_duyet":
                raise Loi("khong_doi", "Yêu cầu này không có bản nháp chờ duyệt.", 409)
            c.execute("UPDATE yeu_cau SET trang_thai='moi', he_so=?, cho_den=NULL, cho_ly_do='', ep_tay=0, cap_nhat=? "
                      "WHERE id=?", (round(min(3.0, max(0.2, y["he_so"] * he_so)), 3), time.time(), yc_id))
            self._ghi_lich_su(c, yc_id, "qt", "cho_duyet", "moi", "dựng lại ×%g" % he_so)

    # ---------- in ảnh + thanh toán ----------
    def cai_dat_thanh_toan(self):
        """Cài đặt chung: tài khoản nhận tiền, bảng giá in, phí giao, chế độ xác nhận (gia_lap | that)."""
        try:
            bg = json.loads(self.lay_cai_dat("in_bang_gia", "") or "null") or BANG_GIA_IN_MAC_DINH
        except ValueError:
            bg = BANG_GIA_IN_MAC_DINH
        return {"ngan_hang": self.lay_cai_dat("tt_ngan_hang", ""), "so_tk": self.lay_cai_dat("tt_so_tk", ""),
                "ten_tk": self.lay_cai_dat("tt_ten_tk", ""), "che_do": self.lay_cai_dat("tt_che_do", "gia_lap"),
                "bang_gia": bg, "phi_giao": int(self.lay_cai_dat("in_phi_giao", "0") or 0)}

    def dat_cai_dat_thanh_toan(self, b, ds_ngan_hang):
        moi = {}
        if "ngan_hang" in b:
            if b["ngan_hang"] not in ds_ngan_hang and b["ngan_hang"] != "":
                raise Loi("ngan_hang", "Ngân hàng không có trong danh sách.")
            moi["tt_ngan_hang"] = b["ngan_hang"]
        if "so_tk" in b:
            s = re.sub(r"[\s.-]", "", str(b["so_tk"] or ""))
            if s and not re.fullmatch(r"[0-9A-Za-z]{4,19}", s):
                raise Loi("so_tk", "Số tài khoản chỉ gồm 4 – 19 chữ số / chữ cái.")
            moi["tt_so_tk"] = s
        if "ten_tk" in b:
            moi["tt_ten_tk"] = sach_chu(b["ten_tk"], 60).upper()
        if "che_do" in b:
            if b["che_do"] not in ("gia_lap", "that"):
                raise Loi("che_do", "Chế độ không hợp lệ.")
            moi["tt_che_do"] = b["che_do"]
        if "phi_giao" in b:
            try:
                p = int(b["phi_giao"] or 0)
            except (TypeError, ValueError):
                raise Loi("phi_giao", "Phí giao phải là số.")
            if not 0 <= p <= 1000000:
                raise Loi("phi_giao", "Phí giao 0 – 1.000.000đ.")
            moi["in_phi_giao"] = str(p)
        if "bang_gia" in b:
            ds = b["bang_gia"]
            if not isinstance(ds, list) or not 1 <= len(ds) <= 10:
                raise Loi("bang_gia", "Bảng giá in cần 1 – 10 dòng.")
            sach, da_co = [], set()
            for x in ds:
                ten = sach_chu((x or {}).get("ten") if isinstance(x, dict) else None, 40)
                try:
                    gia = int((x or {}).get("gia"))
                except (TypeError, ValueError, AttributeError):
                    raise Loi("bang_gia", "Giá in phải là số.")
                if not ten or not 0 < gia <= 10000000:
                    raise Loi("bang_gia", "Mỗi dòng cần tên cỡ ảnh và giá 1 – 10.000.000đ.")
                ma = re.sub(r"[^a-z0-9x]", "", ten.lower().replace(" ", ""))[:20] or "co%d" % len(sach)
                while ma in da_co:
                    ma += "_"
                da_co.add(ma)
                sach.append({"ma": ma, "ten": ten, "gia": gia})
            moi["in_bang_gia"] = json.dumps(sach, ensure_ascii=False)
        for k, v in moi.items():
            self.dat_cai_dat(k, v)

    def tao_don_in(self, d, a, phien, b):
        """Khách đặt in một ảnh. b = co, so_luong, ho_ten, sdt, nhan, dia_chi, ghi_chu, yeu_cau (không bắt buộc)."""
        if not d.get("cho_dat_in"):
            raise Loi("khong_cho_in", "Trang này chưa nhận đặt in ảnh.", 403)
        cd = self.cai_dat_thanh_toan()
        co = [x for x in cd["bang_gia"] if x["ma"] == b.get("co")]
        if not co:
            raise Loi("co", "Bạn chọn cỡ ảnh in giúp nhé.")
        try:
            sl = int(b.get("so_luong"))
        except (TypeError, ValueError):
            raise Loi("so_luong", "Số lượng in phải là số.")
        if not 1 <= sl <= 50:
            raise Loi("so_luong", "Mỗi ảnh in 1 – 50 tấm nhé.")
        ten = sach_chu(b.get("ho_ten"), 60)
        if len(ten) < 2:
            raise Loi("ho_ten", "Bạn ghi họ tên để studio giao ảnh đúng người nhé.")
        sdt = re.sub(r"[\s.()-]", "", str(b.get("sdt") or ""))
        if not DT_VN.fullmatch(sdt):
            raise Loi("sdt", "Số điện thoại chưa đúng (10 số, vd 0912 345 678).")
        nhan = b.get("nhan")
        if nhan not in NHAN_ANH:
            raise Loi("nhan", "Bạn chọn cách nhận ảnh nhé.")
        dia_chi = sach_chu(b.get("dia_chi"), 200) if nhan == "giao" else ""
        if nhan == "giao" and len(dia_chi) < 6:
            raise Loi("dia_chi", "Bạn ghi địa chỉ giao ảnh nhé.")
        ghi_chu = sach_chu(b.get("ghi_chu"), 200)
        yc = b.get("yeu_cau")
        bay_gio = time.time()
        with self.ghi() as c:
            if c.execute("SELECT COUNT(*) FROM don_in WHERE nguoi=? AND tao_luc > ?", (phien["nguoi"], bay_gio - 3600)).fetchone()[0] >= 30:
                raise Loi("nhieu_qua", "Bạn đặt nhiều đơn quá, nghỉ một lát rồi đặt tiếp nhé.", 429)
            if yc is not None:
                y = c.execute("SELECT anh, nguoi FROM yeu_cau WHERE id=?", (int(yc) if str(yc).isdigit() else -1,)).fetchone()
                if not y or y["anh"] != a["id"] or y["nguoi"] != phien["nguoi"]:
                    yc = None
                else:
                    yc = int(yc)
            i = c.execute(
                "INSERT INTO don_in(du_an, anh, nguoi, co, ten_co, so_luong, don_gia, thanh_tien, ho_ten, sdt, nhan, dia_chi, "
                "ghi_chu, yeu_cau, trang_thai, tao_luc, cap_nhat) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'cho_tt', ?, ?)",
                (d["id"], a["id"], phien["nguoi"], co[0]["ma"], co[0]["ten"], sl, co[0]["gia"], sl * co[0]["gia"], ten, sdt,
                 nhan, dia_chi, ghi_chu, yc, bay_gio, bay_gio)).lastrowid
            c.execute("UPDATE nguoi SET ten=? WHERE id=? AND ten=''", (ten[:40], phien["nguoi"]))
            # đơn mới làm đổi số tiền: huỷ lượt chuyển khoản đang chờ (lần bấm Thanh toán sau tạo mã mới đúng tổng)
            c.execute("UPDATE thanh_toan SET trang_thai='huy' WHERE nguoi=? AND du_an=? AND trang_thai='cho'", (phien["nguoi"], d["id"]))
        return i

    def don_in(self, i):
        return self.mot("SELECT o.*, a.ten_goc, a.duong_goc, a.phien_ban FROM don_in o JOIN anh a ON a.id=o.anh WHERE o.id=?", i)

    def ds_don_in(self, du_an, nguoi=None):
        sql = ("SELECT o.*, a.ten_goc, a.duong_goc, a.phien_ban, y.trang_thai AS tt_yeu_cau FROM don_in o JOIN anh a ON a.id=o.anh "
               "LEFT JOIN yeu_cau y ON y.id=o.yeu_cau WHERE o.du_an=?")
        a = [du_an]
        if nguoi is not None:
            sql += " AND o.nguoi=?"
            a.append(nguoi)
        return self.nhieu(sql + " ORDER BY o.id DESC", *a)

    def doi_don_in(self, i, hanh_dong, vai, nguoi=None):
        with self.ghi() as c:
            o = c.execute("SELECT * FROM don_in WHERE id=?", (i,)).fetchone()
            if not o:
                raise Loi("khong_co", "Không có đơn này.", 404)
            buoc = CHUYEN_DON.get((o["trang_thai"], hanh_dong))
            if not buoc:
                raise Loi("khong_doi", "Đơn đang ở trạng thái “%s”, không làm được việc này." % TT_DON.get(o["trang_thai"]), 409)
            den, ai = buoc
            if not (vai in ai or ("chu" in ai and nguoi is not None and nguoi == o["nguoi"])):
                raise Loi("khong_quyen", "Bạn không có quyền làm việc này.", 403)
            c.execute("UPDATE don_in SET trang_thai=?, cap_nhat=? WHERE id=?", (den, time.time(), i))
            if den == "huy":
                c.execute("UPDATE thanh_toan SET trang_thai='huy' WHERE nguoi=? AND du_an=? AND trang_thai='cho'", (o["nguoi"], o["du_an"]))
        return den

    def _ma_thanh_toan(self, c):
        chu = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        while True:
            ma = "LP" + "".join(secrets.choice(chu) for _ in range(6))
            if not c.execute("SELECT 1 FROM thanh_toan WHERE ma=?", (ma,)).fetchone():
                return ma

    def tao_thanh_toan(self, d, nguoi):
        """Gom mọi đơn 'chờ thanh toán' của người này thành MỘT lần chuyển khoản (mã LPxxxxxx trong nội dung)."""
        cd = self.cai_dat_thanh_toan()
        if not cd["ngan_hang"] or not cd["so_tk"]:
            raise Loi("chua_cai_tk", "Studio chưa cài tài khoản nhận tiền. Bạn nhắn studio giúp nhé.", 503)
        with self.ghi() as c:
            don = [dict(r) for r in c.execute("SELECT id, thanh_tien, nhan FROM don_in WHERE du_an=? AND nguoi=? AND trang_thai='cho_tt' "
                                              "ORDER BY id", (d["id"], nguoi))]
            if not don:
                raise Loi("khong_co_don", "Bạn chưa có đơn in nào cần thanh toán.")
            ids = [o["id"] for o in don]
            phi = cd["phi_giao"] if any(o["nhan"] == "giao" for o in don) else 0
            tong = sum(o["thanh_tien"] for o in don) + phi
            cu = c.execute("SELECT * FROM thanh_toan WHERE du_an=? AND nguoi=? AND trang_thai='cho' ORDER BY id DESC",
                           (d["id"], nguoi)).fetchone()
            if cu and json.loads(cu["don"]).get("ds") == ids and cu["so_tien"] == tong and cu["so_tk"] == cd["so_tk"]:
                return self._tt(dict(cu))
            c.execute("UPDATE thanh_toan SET trang_thai='huy' WHERE du_an=? AND nguoi=? AND trang_thai='cho'", (d["id"], nguoi))
            i = c.execute("INSERT INTO thanh_toan(du_an, nguoi, ma, so_tien, don, trang_thai, ngan_hang, so_tk, tao_luc) "
                          "VALUES(?, ?, ?, ?, ?, 'cho', ?, ?, ?)",
                          (d["id"], nguoi, self._ma_thanh_toan(c), tong, json.dumps({"ds": ids, "phi_giao": phi}),
                           cd["ngan_hang"], cd["so_tk"], time.time())).lastrowid
            c.executemany("UPDATE don_in SET thanh_toan=? WHERE id=?", [(i, x) for x in ids])
        return self.thanh_toan(i)

    @staticmethod
    def _tt(r):
        r["don"], r["phi_giao"] = json.loads(r["don"]).get("ds", []), json.loads(r["don"]).get("phi_giao", 0)
        return r

    def thanh_toan(self, i):
        r = self.mot("SELECT * FROM thanh_toan WHERE id=?", i)
        return self._tt(r) if r else None

    def ds_thanh_toan(self, du_an, nguoi=None):
        sql, a = "SELECT * FROM thanh_toan WHERE du_an=?", [du_an]
        if nguoi is not None:
            sql += " AND nguoi=?"
            a.append(nguoi)
        return [self._tt(r) for r in self.nhieu(sql + " ORDER BY id DESC", *a)]

    def xac_nhan_thanh_toan(self, i, boi, ghi="", so_tien=None):
        """Đã nhận tiền: lượt chuyển khoản -> da_nhan, các đơn trong đó -> đã thanh toán (chờ in).
        boi: 'qt' (studio tự xem app ngân hàng) | 'gia_lap' | 'ngan_hang' (dịch vụ báo biến động số dư)."""
        with self.ghi() as c:
            t = c.execute("SELECT * FROM thanh_toan WHERE id=?", (i,)).fetchone()
            if not t:
                raise Loi("khong_co", "Không có lượt thanh toán này.", 404)
            if t["trang_thai"] != "cho":
                raise Loi("khong_doi", "Lượt thanh toán này đang “%s”." % TT_THANH_TOAN.get(t["trang_thai"]), 409)
            if so_tien is not None and int(so_tien) < t["so_tien"]:
                raise Loi("thieu_tien", "Số tiền nhận được ít hơn số tiền đơn.", 409)
            c.execute("UPDATE thanh_toan SET trang_thai='da_nhan', xac_nhan_boi=?, ghi=?, xac_nhan_luc=? WHERE id=?",
                      (boi, sach_chu(ghi, 300), time.time(), i))
            ids = json.loads(t["don"]).get("ds", [])
            c.executemany("UPDATE don_in SET trang_thai='da_tt', cap_nhat=? WHERE id=? AND trang_thai='cho_tt'",
                          [(time.time(), x) for x in ids])
        return self.thanh_toan(i)

    def bao_co(self, noi_dung, so_tien, ghi="", boi="ngan_hang"):
        """Ngân hàng báo tiền vào: tìm mã LPxxxxxx trong nội dung; đủ tiền thì xác nhận. Trả lượt đã xác nhận hoặc None."""
        import thanh_toan as T
        for ma in T.MA_DON.findall(str(noi_dung or "").upper().replace(" ", "")):
            t = self.mot("SELECT id, so_tien, trang_thai FROM thanh_toan WHERE ma=?", ma)
            if t and t["trang_thai"] == "cho" and int(so_tien) >= t["so_tien"]:
                return self.xac_nhan_thanh_toan(t["id"], boi, ghi, so_tien)
        return None

    # ---------- thống kê cho chủ studio ----------
    def thong_ke(self, du_an):
        dem = {r["trang_thai"]: r["n"] for r in self.nhieu(
            "SELECT trang_thai, COUNT(*) AS n FROM yeu_cau WHERE du_an=? GROUP BY trang_thai", du_an)}
        return {
            "so_anh": self.mot("SELECT COUNT(*) AS n FROM anh WHERE du_an=?", du_an)["n"],
            "so_khach": self.mot("SELECT COUNT(*) AS n FROM nguoi WHERE du_an=? AND vai='khach'", du_an)["n"],
            "so_tim": self.mot("SELECT COUNT(*) AS n FROM tim t JOIN anh a ON a.id=t.anh WHERE a.du_an=?", du_an)["n"],
            "yeu_cau": dem,
            "khen_nhieu": self.nhieu(
                "SELECT a.id, a.ma, a.ten_goc, a.phien_ban, COUNT(*) AS n FROM tim t JOIN anh a ON a.id=t.anh "
                "WHERE a.du_an=? GROUP BY a.id ORDER BY n DESC, a.thu_tu LIMIT 24", du_an),
            "album": self.nhieu(
                "SELECT a.id, a.ma, a.ten_goc, a.duong_goc, a.phien_ban FROM chon h JOIN anh a ON a.id=h.anh "
                "WHERE a.du_an=? ORDER BY a.thu_tu, a.id", du_an),
        }
