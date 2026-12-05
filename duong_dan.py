#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MỘT CHỖ DUY NHẤT giữ đường dẫn tới phần mềm ngoài (duong_dan.json). Không mã nào khác được ghi cứng đường dẫn.

  python3 duong_dan.py                   kiểm mọi đường dẫn
  python3 duong_dan.py tim               chỗ nào hỏng thì dò (CHỈ BÁO, không đổi gì)
  python3 duong_dan.py sua               dò; thấy đúng 1 chỗ thì tự cập nhật, thấy nhiều chỗ thì để người dùng chọn
  python3 duong_dan.py dat MA "đường"    đặt tay (kiểm dấu vết trước khi lưu)

Trong mã:  import duong_dan; p = duong_dan.lay("loop_retouch")   -> lỗi KhongThay thì việc chuyển sang CHỜ, không làm mò.
Nhận ra phần mềm bằng DẤU VẾT (các tệp phải có) chứ không bằng tên thư mục: đổi tên ổ, chuyển ổ vẫn tìm ra,
và không nhầm sang bản Loop cũ (bản cũ thiếu hang_xuat.py, tro_ly.py)."""
import json
import os
import re
import sys
import time

GOC = os.path.dirname(os.path.abspath(__file__))
TEP = os.environ.get("TK_DUONG_DAN") or os.path.join(GOC, "duong_dan.json")
if os.name == "nt":       # Windows: dò mọi ổ đang cắm (ổ rời đổi chữ cái vẫn thấy)
    _MAC_DINH = ";".join(["%s:\\" % c for c in "DEFGHIJKLMNOPQRSTUVWXYZ" if os.path.isdir("%s:\\" % c)]
                         + ["~/Documents", "~/Desktop"])
else:
    _MAC_DINH = "/Volumes:~/Documents:~/Desktop"
NOI_DO = [p for p in os.environ.get("TK_NOI_DO", _MAC_DINH).split(os.pathsep) if p]   # Mac ":" · Windows ";"
SAU, HET_GIO = 6, 60
BO = re.compile(r"^\.|^node_modules$|^nang_cap_|^_BAN CU$|^_BAN_CU$|\.app$|\.lrdata$|^Library$|^\$RECYCLE|^Macintosh HD$", re.I)


class KhongThay(Exception):
    pass


def doc():
    with open(TEP, encoding="utf-8") as f:
        return json.load(f)


def luu(d):
    with open(TEP + ".tam", "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(TEP + ".tam", TEP)


def day_du(p):
    p = os.path.expanduser(p)
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(GOC, p))


def dung(p, dau_vet):
    return os.path.isdir(p) and all(os.path.exists(os.path.join(p, t)) for t in dau_vet)


def lay(ma):
    m = doc()[ma]
    p = day_du(m["duong"])
    if not dung(p, m["dau_vet"]):
        raise KhongThay(f"{m['mo_ta']}: không thấy ở {p} (ổ chưa cắm hoặc đã chuyển). Chạy: python3 duong_dan.py sua")
    return p


def do(cac_ma, d):
    """Dò một lượt cho nhiều mã. Trả ({mã: [chỗ thấy]}, đã dò hết hay bị hết giờ)."""
    thay, het = {k: [] for k in cac_ma}, time.time() + HET_GIO
    for noi in NOI_DO:
        noi = os.path.expanduser(noi)
        for tm, con, _ in os.walk(noi):
            if time.time() > het:
                return thay, False
            con[:] = [] if tm[len(noi):].count(os.sep) >= SAU else \
                [c for c in con if not BO.search(c) and not os.path.islink(os.path.join(tm, c))]
            for k in cac_ma:
                if dung(tm, d[k]["dau_vet"]):
                    thay[k].append(tm)
    return thay, True


def doi(d, k, moi):
    cu = d[k]["duong"]
    d[k].setdefault("truoc", []).append({"duong": cu, "doi_luc": time.strftime("%Y-%m-%d %H:%M")})
    d[k]["duong"] = moi
    luu(d)
    print(f"  ĐÃ ĐỔI {k}: {cu}  ->  {moi}")


def kiem(sua=False, tim=False):
    d, hong = doc(), []
    for k, m in d.items():
        p = day_du(m["duong"])
        ok = dung(p, m["dau_vet"])
        print(("ĐÚNG  " if ok else "HỎNG  ") + f"{k}: {p}")
        if not ok:
            hong.append(k)
    can = [k for k in hong if d[k].get("tu_do", True)]
    for k in set(hong) - set(can):
        print(f"  {k}: không tự dò, đặt tay: python3 duong_dan.py dat {k} \"đường dẫn\"")
    if can and (sua or tim):
        thay, du = do(can, d)
        for k in can:
            ds = thay[k]
            if len(ds) == 1 and sua and du:
                doi(d, k, ds[0])
                hong.remove(k)
            elif ds:
                print(f"  {k}: thấy {len(ds)} chỗ" + ("" if du else " (chưa dò hết)") + ", hãy chọn rồi dùng lệnh dat:")
                for x in ds:
                    print("     ", x)
            else:
                print(f"  {k}: không thấy ở đâu" + (" (ổ chưa cắm?)" if du else " (hết giờ, chưa dò hết)"))
    elif can:
        print("  Chạy: python3 duong_dan.py sua")
    return 1 if hong else 0


def main(a):
    if a[:1] == ["dat"] and len(a) == 3:
        d, p = doc(), os.path.normpath(os.path.abspath(os.path.expanduser(a[2])))
        if a[1] not in d:
            print("Không có mã", a[1], "- các mã:", ", ".join(d))
            return 2
        thieu = [t for t in d[a[1]]["dau_vet"] if not os.path.exists(os.path.join(p, t))]
        if thieu:
            print("KHÔNG LƯU – thư mục này thiếu:", ", ".join(thieu))
            return 1
        doi(d, a[1], p)
        return 0
    if a and a[0] not in ("tim", "sua"):
        print(__doc__)
        return 2
    return kiem(sua=a[:1] == ["sua"], tim=a[:1] == ["tim"])


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8")          # Windows: in tiếng Việt qua ống không lỗi
        except (AttributeError, ValueError):
            pass
    sys.exit(main(sys.argv[1:]))
