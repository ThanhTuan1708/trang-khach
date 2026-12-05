#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SỔ DỰ ÁN TRANG KHÁCH (không cần thư viện ngoài)
  python3 so.py                      tình trạng: đang làm, tiếp theo, đường dẫn, nhật ký gần nhất
  python3 so.py mo "việc | file"     ghi TRƯỚC khi làm (cấp số)
  python3 so.py dong SỐ              xoá việc đang làm đó
  python3 so.py ghi "việc | vì sao | file: hàm | đã thử | chưa xong"     ghi SAU khi làm
  python3 so.py tim "từ khoá"        tìm trong mọi sổ"""
import os
import re
import subprocess
import sys
import time

try:
    import fcntl                                          # Mac / Linux
except ImportError:                                       # Windows: không có fcntl, khoá bằng msvcrt
    fcntl = None
    import msvcrt

os.environ.setdefault("PYTHONIOENCODING", "utf-8")       # duong_dan.py (chạy con) in tiếng Việt không lỗi
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

GOC = os.path.dirname(os.path.abspath(__file__))
SO = os.environ.get("TK_SO") or os.path.join(GOC, "SO")
DL, NK, TT = (os.path.join(SO, t) for t in ("DANG_LAM.md", "NHAT_KY.md", "TIEP_THEO.md"))
MUC = ("Vì sao", "Ở đâu", "Đã thử", "Chưa xong")


def doc(f):
    with open(f, encoding="utf-8") as h:
        return h.read()


def luu(f, t):
    with open(f + ".tam", "w", encoding="utf-8", newline="\n") as h:   # luôn LF, Mac và Windows ghi giống nhau
        h.write(t)
        h.flush()
        os.fsync(h.fileno())
    os.replace(f + ".tam", f)


def lam(a):
    luc = time.strftime("%d/%m/%Y %H:%M")
    if not a:
        print(doc(DL).strip() + "\n\n" + doc(TT).strip() + "\n\n# ĐƯỜNG DẪN", flush=True)
        subprocess.run([sys.executable, os.path.join(GOC, "duong_dan.py")])
        print("\n# GẦN NHẤT")
        print("\n".join(re.split(r"(?m)^(?=## )", doc(NK))[1:4]).strip() or "(chưa có)")
    elif a[0] == "mo" and len(a) == 2:
        so = max([int(x) for x in re.findall(r"(?m)^- \[V(\d+)\]", doc(DL))] or [0]) + 1
        luu(DL, doc(DL).rstrip() + f"\n- [V{so}] {luc} · {a[1]}\n")
        print(f"V{so}")
    elif a[0] == "dong" and len(a) == 2:
        so = a[1].lstrip("Vv")
        ds = doc(DL).splitlines()
        moi = [x for x in ds if not x.startswith(f"- [V{so}]")]
        if len(moi) == len(ds):
            print("Không có việc V" + so)
            return 1
        luu(DL, "\n".join(moi) + "\n")
        print("Đã đóng V" + so)
    elif a[0] == "ghi" and len(a) == 2:
        p = [x.strip() for x in a[1].split("|")]
        if len(p) != 5 or not all(p):
            print("Cần đủ 5 phần cách nhau bằng |: việc | vì sao | file: hàm | đã thử | chưa xong")
            return 1
        so = max([int(x) for x in re.findall(r"(?m)^## TK-(\d+)", doc(NK))] or [0]) + 1
        dau, *cu = re.split(r"(?m)^(?=## )", doc(NK))
        bai = f"## TK-{so:03d} · {luc} · {p[0]}\n" + "".join(f"- {m}: {x}\n" for m, x in zip(MUC, p[1:])) + "\n"
        luu(NK, dau + bai + "".join(cu))
        print(f"TK-{so:03d}")
    elif a[0] == "tim" and len(a) == 2:
        for t in sorted(os.listdir(SO)):
            if t.endswith(".md"):
                for i, x in enumerate(doc(os.path.join(SO, t)).splitlines(), 1):
                    if a[1].lower() in x.lower():
                        print(f"{t}:{i}: {x}")
    else:
        print(__doc__)
        return 2
    return 0


def khoa(k):
    """Khoá độc quyền: hai phiên ghi cùng lúc không mất dòng. Tệp đóng thì tự mở khoá."""
    if fcntl:
        fcntl.flock(k, fcntl.LOCK_EX)
        return
    while True:
        try:
            msvcrt.locking(k.fileno(), msvcrt.LK_NBLCK, 1)
            return
        except OSError:
            time.sleep(0.05)


if __name__ == "__main__":
    with open(os.path.join(SO, ".khoa"), "w") as k:
        khoa(k)
        sys.exit(lam(sys.argv[1:]))
