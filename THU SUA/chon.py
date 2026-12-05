"""Chọn 20 ảnh từ 2 dự án ĐÃ XONG (chỉ đọc JSON) -> viec.json. Không đụng PHUC (Loop đang làm)."""
import glob, json, os, sys
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(GOC))
import duong_dan
D = duong_dan.lay("du_lieu_retouch")
YC = [("A", "Sáng hơn", {"phoi_sang": .3}), ("A", "Ấm hơn", {"nhiet_do_k": 500}), ("A", "Bớt vàng", {"nhiet_do_k": -500}),
      ("A", "Da mịn hơn", {"dm_min": 25}), ("A", "Răng trắng hơn", {"trang_rang": 40}), ("A", "Mặt sáng hơn", {"sang_mat": 35}),
      ("A", "Màu tươi hơn", {"do_tuoi": 20}), ("A", "Da hồng hào", {"hong_da": 25}), ("A", "Bớt quầng thâm", {"quang_tham": 45}),
      ("A", "Mắt sáng hơn", {"mat_sang": 35}), ("B", "Thon mặt", {"thon_mat": 25}), ("B", "Mắt to hơn", {"mat_to": 20}),
      ("B", "Thon người", {"thon_nguoi": 25}), ("B", "Gọt cằm", {"v_line": 25}), ("B", "Xoay thẳng 2 độ", {"xoay": 2}),
      ("B", "Cắt gần hơn", {"phong": 15}), ("X", "Xoá vật trong vùng khoanh", {}), ("X", "Xoá vật trong vùng khoanh", {}),
      ("X", "Xoá vật trong vùng khoanh", {}), ("X", "Xoá vật trong vùng khoanh", {})]
ung = []
for pid in ("20261201214147-1a74ac", "20261203085530-abe984"):
    m = os.path.join(D, "du_an", pid)
    ds = []
    for f in sorted(glob.glob(m + "/phien/*.json")):
        j = json.load(open(f))
        if j.get("ts", {}).get("lut", "").startswith("_hoc_anh/ev_") and os.path.exists(j["duong"]): ds.append(j)
    ds.sort(key=lambda j: j["duong"])
    ung.append([ds[int((i + .5) * len(ds) / 10)] for i in range(10)])
viec = []
for i, (loai, ten, d) in enumerate(YC):
    j = ung[i % 2][i // 2]
    viec.append({"so": i + 1, "loai": loai, "yeu_cau": ten, "doi": d, "duong": j["duong"], "ts": j["ts"]})
t = os.path.join(GOC, "viec.json"); json.dump(viec, open(t, "w"), ensure_ascii=False)
for v in viec: print(v["so"], v["loai"], v["yeu_cau"], os.path.basename(v["duong"]), v["ts"]["lut"][-28:])
