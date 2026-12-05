"""Làm MỘT việc rồi thoát (python của Loop, bản sao, trong lồng). sua.py <số>"""
import json, os, sys, time
GOC = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(GOC, "ban_sao"); KQ = os.path.join(GOC, "ket_qua")
os.environ["LOOP_RETOUCH_DU_LIEU"] = os.path.join(GOC, "du_lieu"); os.chdir(B); sys.path.insert(0, B)
import cv2, numpy as np
import loop_retouch as lr
ca = lr.ca
assert os.path.realpath(lr.__file__).startswith(os.path.realpath(B)) and os.path.realpath(ca.THU_MUC_CONG_THUC).startswith(os.path.realpath(B))
v = [x for x in json.load(open(os.path.join(GOC, "viec.json"))) if x["so"] == int(sys.argv[1])][0]
t0 = time.time()
g = lr.doc_anh(v["duong"]); mats, ng = lr.phan_tich_co_dem(v["duong"])
src = ca.thu_nho(g, 2048); m = ca.doi_ty_le(mats, max(src.shape[:2]) / max(g.shape[:2]))
def dung(ts, anh=None):
    p = ca.doc_tham_so(ts); th = lr.thieu_du_lieu(p)
    if th: raise ValueError("thiếu: " + ", ".join(th))
    return ca.chinh((src if anh is None else anh).copy(), [dict(x) for x in m], p, ng)
r = {k: v[k] for k in ("so", "loai", "yeu_cau")}; r.update(ten=os.path.basename(v["duong"]), so_mat=len(m))
ts = v["ts"]; a = dung(ts); r["giay_goc"] = round(time.time() - t0, 1)
moi = dict(ts); t1 = time.time()
if v["loai"] == "X":
    # đo quy đổi toạ độ: chấm lên ảnh vào, xem chấm ra ở đâu; khớp phép chiếu bằng 9 chấm, thử trên 4 chấm khác
    H, W = src.shape[:2]
    vao = [(x, y) for y in (.2, .5, .8) for x in (.2, .5, .8)] + [(.35, .35), (.65, .35), (.35, .65), (.65, .65)]
    ra = []
    for x, y in vao:
        s = src.copy(); cv2.circle(s, (int(x * W), int(y * H)), 9, (255, 0, 255), -1)
        o = dung(ts, s); 
        if o.shape != a.shape: ra.append(None); continue
        d = np.abs(o.astype(int) - a).sum(2).astype(np.float32); d[d < 120] = 0; n, nhan, st, tam = cv2.connectedComponentsWithStats((d > 0).astype(np.uint8))
        ra.append(tuple(tam[1 + int(np.argmax(st[1:, 4]))] / np.array(a.shape[1::-1])) if n > 1 else None)
    i9 = [i for i in range(9) if ra[i]]; i4 = [i for i in range(9, 13) if ra[i]]
    r["cham_thay"] = len(i9) + len(i4)
    if len(i9) >= 6 and i4:
        M, _ = cv2.findHomography(np.float32([ra[i] for i in i9]), np.float32([vao[i] for i in i9]), cv2.RANSAC, .01)
        doi = lambda q: cv2.perspectiveTransform(np.float32([[q]]), M)[0, 0]
        e = lambda p, q: float(np.hypot((p[0] - q[0]) * W, (p[1] - q[1]) * H))
        r["lech_px_khong_doi"] = [round(e(ra[i], vao[i]), 1) for i in i4]; r["lech_px_co_doi"] = [round(e(doi(ra[i]), vao[i]), 1) for i in i4]
        # vùng khoanh thử ở góc dưới (xa mặt): toạ độ trên ảnh GIAO -> đổi về ảnh gốc
        q = (.12, .88); z = doi(q); moi["xoa"] = list(ts.get("xoa") or []) + [{"d": [[float(z[0]), float(z[1])]], "r": .03}]
    t1 = time.time()
for k, d in v["doi"].items():
    cu = float(ca.doc_tham_so(ts)[k]) if k in ca.MAC_DINH else None
    if cu is None: raise ValueError("Loop không có thông số " + k)
    moi[k] = cu + d
    r.setdefault("thong_so", {})[k] = [cu, moi[k]]
b = dung(moi); r["giay_sua"] = round(time.time() - t1, 1)
r["cung_co"] = a.shape == b.shape
if r["cung_co"]:
    d = np.abs(a.astype(int) - b).max(2); r["doi_tb"] = round(float(d.mean()), 2); r["phan_tram_diem_doi"] = round(float((d > 4).mean() * 100), 2)
r["lap_lai_giong"] = bool(np.array_equal(a, dung(ts)))
for t, o in (("truoc", a), ("sau", b)):
    cv2.imwrite(os.path.join(KQ, f"{v['so']:02d}_{t}.jpg"), o, [cv2.IMWRITE_JPEG_QUALITY, 90])
f = os.path.join(KQ, f"{v['so']:02d}.json"); json.dump(r, open(f + ".tam", "w"), ensure_ascii=False); os.replace(f + ".tam", f); print(r)
