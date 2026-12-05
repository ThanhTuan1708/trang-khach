# -*- coding: utf-8 -*-
"""Ghi yêu cầu sửa của trang vào mục "Góp ý khách" của Loop Retouch (người dùng chốt 04/12/2026, cách 1).

Đây là NGOẠI LỆ DUY NHẤT của luật "chỉ đọc Loop": chỉ ghi tệp <DU_LIEU Loop>/du_an/<dự án>/gop_y_khach.json,
đúng dạng Loop tự đọc (loop_retouch/gop_y_khach.py): {"phien_ban": 1, "anh": {"<tên RAW không đuôi, chữ thường>": [yêu cầu…]}}.
- Chỉ THÊM yêu cầu mới (id "web-<số>"), không xoá / sửa góp ý có sẵn; ghi lại cùng yêu cầu thì bỏ qua (không nhân đôi).
- Đọc lại tệp ngay trước khi ghi, ghi tệp tạm rồi đổi tên (không để tệp dở).
- Lời khách chỉ là chữ để người chỉnh ĐỌC; Loop không biến nó thành thông số."""
import json
import os
import time

# mã nút trên trang -> mã nút trong Loop (DANH_MUC của gop_y_khach.py)
MA_LOOP = {
    "sang_hon": "sang_hon", "toi_bot": "toi_hon", "am_hon": "am_hon", "lanh_hon": "lanh_hon",
    "mau_tuoi": "tuoi_hon", "min_da": "min_da", "da_hong": "hong_da", "mat_sang": "sang_da",
    "quang_tham": "quang_tham", "mat_long_lanh": "mat_sang", "trang_rang": "trang_rang",
    "xoa_vat": "xoa_vat", "thon_mat": "thon_mat", "mat_to": "mat_to", "thon_nguoi": "thon_nguoi",
    "got_cam": "v_line", "xoay_thang": "xoay", "cat_lai": "cat_lai",
    "mo_mat": "mo_mat", "ghep_mat": "ghep_mat", "khac": "khac",
}
TEN_TEP = "gop_y_khach.json"


def khoa_anh(ten):
    """Như Loop: tên tệp không đuôi, chữ thường."""
    return os.path.splitext(os.path.basename(str(ten)))[0].strip().lower()


def yeu_cau_loop(y):
    """Yêu cầu của trang -> một yêu cầu dạng Loop."""
    nut = [MA_LOOP[m] for m in y.get("nut") or [] if m in MA_LOOP]
    hs = float(y.get("he_so") or 1)
    muc = "nhe" if hs < 0.8 else "manh" if hs > 1.3 else "vua"
    ghi = str(y.get("ghi_chu") or "").strip()
    if y.get("so_vung"):
        ghi = ("[khách khoanh %d vùng trên trang] " % y["so_vung"] + ghi).strip()
    if not nut and not ghi:
        ghi = "(yêu cầu từ trang khách)"
    return {"id": "web-%d" % y["id"], "luc": time.strftime("%d/%m/%Y %H:%M", time.localtime(y.get("tao_luc") or time.time())),
            "nut": nut[:12], "muc": muc, "nguoi": "co_dau_chu_re" if y.get("vai") == "cdcr" else "khach_moi",
            "ghi_chu": ghi[:500], "trang_thai": "cho", "ap": {}}


def ghi(du_lieu_loop, du_an, duong_raw, y):
    """Thêm một yêu cầu vào Góp ý khách của dự án Loop. Trả True nếu vừa thêm, False nếu đã có."""
    tm = os.path.join(du_lieu_loop, "du_an", du_an)
    if not du_an or os.sep in du_an or not os.path.isdir(tm):
        raise ValueError("không thấy dự án Loop %r" % du_an)
    tep = os.path.join(tm, TEN_TEP)
    try:
        with open(tep, encoding="utf-8") as h:
            d = json.load(h)
        if not isinstance(d, dict) or not isinstance(d.get("anh"), dict):
            raise ValueError("tệp góp ý của Loop không đúng dạng, không ghi đè: " + tep)
    except FileNotFoundError:
        d = {"phien_ban": 1, "anh": {}}
    yc = yeu_cau_loop(y)
    ds = d["anh"].setdefault(khoa_anh(duong_raw), [])
    if any(isinstance(x, dict) and x.get("id") == yc["id"] for x in ds):
        return False
    ds.append(yc)
    tam = tep + ".may_sua.tam"                # khác tên tệp tạm của Loop (.tam)
    with open(tam, "w", encoding="utf-8") as h:
        json.dump(d, h, ensure_ascii=False, indent=1)
    os.replace(tam, tep)
    return True
