# -*- coding: utf-8 -*-
"""QUY ĐỔI góp ý của khách -> thông số Loop Retouch (thuần Python, thử được trên mọi máy).

- Chỉ dùng dữ liệu đã kiểm ở trang: mã nút (danh sách cố định) + vùng khoanh (0..1). Lời khách gõ KHÔNG tới đây.
- Mỗi nút = một bước đổi CÓ GIỚI HẠN theo khoảng của thanh trượt trong Loop (loi_chinh_anh.py, hàm _s).
- he_so: studio bảo "dựng lại nhẹ / mạnh hơn" -> nhân bước đổi.
- Vùng khoanh nằm trên ảnh GIAO (đã qua cat_xoay của Loop) -> tính ngược về ảnh GỐC cho thanh xoá vật (ts["xoa"]).
Số bước lấy từ bộ thử 20 ảnh (THU SUA/chon.py); chủ studio chấm xong thì chỉnh ở BUOC."""
import math

# mã nút -> [(thông số Loop, bước đổi)]   (khoảng thanh trượt ở GIOI_HAN)
BUOC = {
    "sang_hon": [("phoi_sang", 0.3)],
    "toi_bot": [("phoi_sang", -0.3)],
    "am_hon": [("nhiet_do_k", 500)],
    "lanh_hon": [("nhiet_do_k", -500)],
    "mau_tuoi": [("do_tuoi", 20)],
    "min_da": [("dm_min", 25)],
    "da_hong": [("hong_da", 25)],
    "mat_sang": [("sang_mat", 35)],
    "quang_tham": [("quang_tham", 45)],
    "mat_long_lanh": [("mat_sang", 35)],
    "trang_rang": [("trang_rang", 40)],
    "thon_mat": [("thon_mat", 25)],
    "mat_to": [("mat_to", 20)],
    "thon_nguoi": [("thon_nguoi", 25)],
    "got_cam": [("v_line", 25)],
    "cat_lai": [("phong", 15)],
}
GIOI_HAN = {
    "phoi_sang": (-5, 5), "nhiet_do_k": (2000, 12000), "do_tuoi": (-100, 100), "hong_da": (-100, 100),
    "thon_mat": (-100, 100), "mat_to": (-100, 100), "v_line": (-100, 100), "dich_ngang": (-100, 100),
    "dich_doc": (-100, 100), "quang_tham": (0, 100), "mat_sang": (0, 100), "trang_rang": (0, 100),
    "thon_nguoi": (0, 100), "dm_min": (0, 100), "sang_mat": (0, 100), "xoay": (-15, 15), "phong": (100, 200),
}
MAC_DINH = {"phoi_sang": 0, "nhiet_do_k": 5000, "xoay": 0, "phong": 100, "dich_ngang": 0, "dich_doc": 0}
# máy KHÔNG tự làm (studio làm tay): cần mắt người hoặc việc ngoài khả năng
CAN_TAY = {
    "xoay_thang": "xoay thẳng cần người xem đường chân trời",
    "mo_mat": "mở mắt cần ảnh khác cùng người", "ghep_mat": "ghép mặt cần chọn ảnh nguồn", "khac": "yêu cầu tự do",
}


class CanTay(Exception):
    """Việc này máy không làm: chuyển studio làm tay."""


def kep(k, v):
    a, b = GIOI_HAN.get(k, (-1e9, 1e9))
    return min(b, max(a, v))


def ma_tran_cat_xoay(ts, rong, cao):
    """Đúng phép affine trong loi_chinh_anh.cat_xoay (cv2.getRotationMatrix2D + dịch khung), trên ảnh rong x cao.
    Trả None nếu không xoay / không phóng (ảnh giữ nguyên khung)."""
    goc, phong = float(ts.get("xoay", 0) or 0), float(ts.get("phong", 100) or 100) / 100
    if not goc and phong == 1:
        return None
    W, H = float(rong), float(cao)
    r = math.radians(abs(goc))
    can = math.cos(r) + math.sin(r) * max(W / H, H / W)
    s = can * phong
    t = math.radians(-goc)                                     # getRotationMatrix2D(tâm, -goc, s)
    a, b = s * math.cos(t), s * math.sin(t)
    cx, cy = W / 2, H / 2
    M = [[a, b, (1 - a) * cx - b * cy], [-b, a, b * cx + (1 - a) * cy]]
    du = max(0.0, s - can) / s
    M[0][2] -= float(ts.get("dich_ngang", 0) or 0) / 100 * du * W / 2 * s
    M[1][2] -= float(ts.get("dich_doc", 0) or 0) / 100 * du * H / 2 * s
    return M


def nguoc(M, x, y):
    """Điểm trên ảnh RA (đã cat_xoay) -> điểm trên ảnh VÀO. warpAffine: ra = M · vào."""
    a, b, c = M[0]
    d, e, f = M[1]
    det = a * e - b * d
    x, y = x - c, y - f
    return (e * x - b * y) / det, (-d * x + a * y) / det


def vung_ve_goc(vung, ts, rong, cao):
    """Vùng khoanh [x, y, w, h] (0..1 trên ảnh giao) -> (tâm x, tâm y, bán kính) 0..1 trên ảnh gốc.
    Có khung cắt riêng (cat_w/cat_h) thì chưa quy đổi chắc được -> CanTay (khỏi xoá nhầm chỗ)."""
    cw = float(ts.get("cat_w", 0) or 0)
    if cw > 0 and not ts.get("cat_bo_qua") and max(cw, float(ts.get("cat_h", 0) or 0)) < 0.95:
        raise CanTay("ảnh có khung cắt riêng, chưa quy đổi chắc được vùng khoanh")
    M = ma_tran_cat_xoay(ts, rong, cao)
    ra = []
    for x, y, w, h in vung:
        goc = [(x * rong, y * cao), ((x + w) * rong, y * cao), (x * rong, (y + h) * cao), ((x + w) * rong, (y + h) * cao)]
        if M:
            goc = [nguoc(M, px, py) for px, py in goc]
        xs, ys = [p[0] / rong for p in goc], [p[1] / cao for p in goc]
        x0, x1, y0, y1 = max(0, min(xs)), min(1, max(xs)), max(0, min(ys)), min(1, max(ys))
        ra.append(((x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2))
    return ra


def ke_hoach(ts, nut, vung, he_so, rong, cao):
    """Lập kế hoạch đổi (CHƯA áp): {"buoc": {thông số: bước đổi}, "xoa": [vùng xoá trên ảnh gốc]}.
    Không tự đoán giá trị hiện tại: phiên chỉnh của Loop có thể chỉ lưu thông số khác mặc định,
    giá trị thật do Loop tính (ca.doc_tham_so) -> áp ở dung.py bằng ap()."""
    for n in nut:
        if n in CAN_TAY:
            raise CanTay(CAN_TAY[n])
    buoc = {}
    for n in nut:
        for k, d in BUOC.get(n, []):
            buoc[k] = buoc.get(k, 0) + d * he_so
    if "cat_lai" in nut and vung:                       # cắt lại quanh vùng khoanh: dịch khung về phía tâm vùng
        x, y, w, h = vung[0]
        buoc["dich_ngang"] = (x + w / 2 - 0.5) * 200
        buoc["dich_doc"] = (y + h / 2 - 0.5) * 200
    xoa = []
    if "xoa_vat" in nut:
        if not vung:
            raise CanTay("xoá vật mà không có vùng khoanh")
        xoa = [{"d": [[round(cx, 4), round(cy, 4)]], "r": round(max(r, 0.01), 4)}
               for cx, cy, r in vung_ve_goc(vung, ts, rong, cao)]
    if not buoc and not xoa:
        raise CanTay("không có thông số nào để đổi")
    return {"buoc": {k: round(v, 4) for k, v in buoc.items()}, "xoa": xoa}


def ap(ts, kh, gia_tri):
    """Áp kế hoạch lên thông số. gia_tri(k) = giá trị HIỆN TẠI của thông số k (dung.py: Loop tính; thử: mặc định ở đây).
    Trả (thông số mới, {thông số: [cũ, mới]})."""
    moi, ghi = dict(ts), {}
    for k, d in kh["buoc"].items():
        cu = float(gia_tri(k))
        moi[k] = round(kep(k, cu + d), 3)
        ghi[k] = [round(cu, 3), moi[k]]
    if kh["xoa"]:
        moi["xoa"] = list(ts.get("xoa") or []) + kh["xoa"]
        ghi["xoa"] = [len(ts.get("xoa") or []), len(moi["xoa"])]
    return moi, ghi


def gia_tri_mac_dinh(ts):
    """Chỉ để thử khi không có Loop: giá trị trong ts, thiếu thì mặc định ở đây (thường 0)."""
    return lambda k: ts.get(k, MAC_DINH.get(k, 0)) or 0
