"""DỰNG MỘT BẢN NHÁP rồi thoát. Chạy bằng python của Loop, trên BẢN SAO (ban_sao/), trong lồng macOS (long.sb):
không mạng, không ghi vào Loop / dữ liệu Loop. Cách gọi Loop giống hệt THU SUA/sua.py (đã chạy thật 1/20 ảnh).
  dung.py <tệp việc .json>   -> ghi ảnh JPEG (việc["ra"]) + <tệp việc>.kq.json
CHƯA CHẠY VỚI LOOP THẬT (viết trên Windows 04/12/2026): lần đầu trên Mac có thể phải sửa."""
import json
import os
import sys
import time

GOC = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(GOC, "ban_sao")
os.environ["LOOP_RETOUCH_DU_LIEU"] = os.path.join(GOC, "du_lieu", "loop_tam")    # Loop bản sao không đụng dữ liệu thật
os.chdir(B)
sys.path.insert(0, B)
sys.path.append(GOC)          # quy_doi.py (thuần Python, chỉ đọc)
import cv2                 # noqa: E402
import numpy as np         # noqa: E402
import loop_retouch as lr  # noqa: E402
import quy_doi             # noqa: E402

ca = lr.ca
assert os.path.realpath(lr.__file__).startswith(os.path.realpath(B)), "không phải bản sao Loop"
assert os.path.realpath(ca.THU_MUC_CONG_THUC).startswith(os.path.realpath(B)), "bảng màu không phải bản sao"

tep = sys.argv[1]
with open(tep, encoding="utf-8") as f:
    v = json.load(f)
kq = {}


def xong(**k):
    kq.update(k)
    with open(tep + ".kq.tam", "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False)
    os.replace(tep + ".kq.tam", tep + ".kq.json")
    sys.exit(0)


for k in v["ke_hoach"]["buoc"]:
    if k not in ca.MAC_DINH:
        xong(loi="tay", ly_do="Loop bản này không có thông số " + k)
p0 = ca.doc_tham_so(v["ts"])          # giá trị THẬT (phiên chỉnh có thể chỉ lưu thông số khác mặc định)
moi, kq["thong_so"] = quy_doi.ap(v["ts"], v["ke_hoach"], lambda k: p0[k])
kq["moi"] = moi

t0 = time.time()
g = lr.doc_anh(v["duong"])
mats, ng = lr.phan_tich_co_dem(v["duong"])
src = ca.thu_nho(g, 2048)
m = ca.doi_ty_le(mats, max(src.shape[:2]) / max(g.shape[:2]))


def dung(ts):
    p = ca.doc_tham_so(ts)
    th = lr.thieu_du_lieu(p)
    if th:
        xong(loi="cho", ly_do="thiếu dữ liệu Loop: " + ", ".join(th))
    return ca.chinh(src.copy(), [dict(x) for x in m], p, ng)


a = dung(v["ts"])                    # bản như đã giao (để tự kiểm: đổi đúng chỗ chưa)
b = dung(moi)
kq["giay"] = round(time.time() - t0, 1)
kq["cung_co"] = a.shape == b.shape
if kq["cung_co"]:
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(2)
    kq["doi_tb"] = round(float(d.mean()), 2)
    kq["phan_tram_doi"] = round(float((d > 12).mean() * 100), 2)
    if v.get("vung"):                # chỉ xoá vật: ngoài vùng khoanh (nới 30%) gần như không được đổi
        H, W = d.shape
        ngoai = np.ones((H, W), bool)
        for x, y, w, h in v["vung"]:
            x0, y0 = int(max(0, x - w * .3) * W), int(max(0, y - h * .3) * H)
            x1, y1 = int(min(1, x + w * 1.3) * W), int(min(1, y + h * 1.3) * H)
            ngoai[y0:y1, x0:x1] = False
        kq["ngoai_vung_doi"] = round(float((d[ngoai] > 12).mean() * 100), 2) if ngoai.any() else 0.0
kq["lap_lai_giong"] = bool(np.array_equal(a, dung(v["ts"])))
cv2.imwrite(v["ra"], b, [cv2.IMWRITE_JPEG_QUALITY, 92])
xong()
