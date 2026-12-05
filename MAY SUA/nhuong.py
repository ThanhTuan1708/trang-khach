# -*- coding: utf-8 -*-
"""CHỐT NHƯỜNG LOOP (chép từ THU SUA/chay.py, đã chạy thật trên Mac 04/12/2026).
Chỉ đọc `ps`, `memory_pressure` và tệp trạng thái của Loop; không gọi vào Loop.
ban() trả "" khi Loop + Evoto rảnh, hoặc lý do đang bận. Máy không phải Mac: luôn "" (để thử)."""
import glob
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import duong_dan      # noqa: E402

LA_MAC = sys.platform == "darwin"


def ban(cua_toi=0):
    """cua_toi=1: đang chạy việc của mình -> ngưỡng bộ nhớ thấp hơn (đừng tự tắt vì chính mình)."""
    if not LA_MAC:
        return ""
    try:
        D = duong_dan.lay("du_lieu_retouch")
        duong_dan.lay("loop_retouch")
    except duong_dan.KhongThay as e:
        return str(e)
    ps = subprocess.run(["ps", "-Ao", "pid=,%cpu=,command="], capture_output=True, text=True).stdout
    for l in ps.splitlines():
        try:
            _, c, cmd = l.split(None, 2)
        except ValueError:
            continue
        if "dung.py" in cmd or "may_sua.py" in cmd:
            continue
        if ("loop_retouch_app.py" in cmd or "/loop_retouch.py" in cmd) and float(c) > 25:
            return "Loop dùng %s%% CPU" % c
        if "Evoto.app/Contents/MacOS/Evoto" in cmd and float(c) > 40:
            return "Evoto dùng %s%% CPU" % c
    try:
        with open(os.path.join(D, "hang_xuat.json"), encoding="utf-8") as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = {}
    if any(x.get("tt") == "dang" for x in h.get("ds", [])):
        return "Loop đang xuất"
    for f in glob.glob(os.path.join(glob.escape(D), "du_an", "*", "evoto_tien_do*.json")):
        try:
            if time.time() - os.path.getmtime(f) < 120:
                return "Loop đang học Evoto"
        except OSError:
            return "tệp học đang đổi"
    m = re.search(r"free percentage: (\d+)", subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True).stdout)
    if m and int(m[1]) < (15 if cua_toi else 35):
        return "bộ nhớ trống %s%%" % m[1]
    return ""
