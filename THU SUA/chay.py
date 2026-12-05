#!/usr/bin/env python3
"""CHỐT NHƯỜNG LOOP: chỉ làm khi Loop + Evoto rảnh 10 phút liền; đang làm mà Loop động đậy thì tắt việc của mình ngay (làm lại sau).
Chỉ đọc ps + tệp trạng thái, không gọi vào Loop.  chay.py [giờ tối đa]   |  chay.py xem"""
import fcntl, glob, json, os, re, signal, subprocess, sys, time
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(GOC))
import duong_dan
RANH = int(os.environ.get("TK_RANH", 600)); NK = os.path.join(GOC, "chay.log")
def log(s):
    with open(NK, "a") as f: f.write(time.strftime("%d/%m %H:%M:%S ") + s + "\n")
    print(s, flush=True)
def ban(cua_toi=0):
    try: D = duong_dan.lay("du_lieu_retouch"); duong_dan.lay("loop_retouch")
    except duong_dan.KhongThay as e: return str(e)
    ps = subprocess.run(["ps", "-Ao", "pid=,%cpu=,command="], capture_output=True, text=True).stdout
    for l in ps.splitlines():
        p, c, cmd = l.split(None, 2)
        if "sua.py" in cmd or "chep.py" in cmd: continue
        if ("loop_retouch_app.py" in cmd or "/loop_retouch.py" in cmd) and float(c) > 25: return f"Loop dùng {c}% CPU"
        if "Evoto.app/Contents/MacOS/Evoto" in cmd and float(c) > 40: return f"Evoto dùng {c}% CPU"
    try: h = json.load(open(os.path.join(D, "hang_xuat.json")))
    except (OSError, ValueError): return "không đọc được hàng xuất"
    if any(x.get("tt") == "dang" for x in h.get("ds", [])): return "Loop đang xuất"
    for f in glob.glob(os.path.join(D, "du_an", "*", "evoto_tien_do*.json")):
        try:
            if time.time() - os.path.getmtime(f) < 120: return "Loop đang học Evoto"
        except OSError: return "tệp học đang đổi"
    m = re.search(r"free percentage: (\d+)", subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True).stdout)
    if m and int(m[1]) < (15 if cua_toi else 35): return f"bộ nhớ trống {m[1]}%"
    return ""
def lenh(ten, *a, py=None):
    py = py or os.path.join(duong_dan.lay("python_retouch"), "bin", "python")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OPENCV_LOG_LEVEL="ERROR")
    os.makedirs(os.path.join(GOC, "du_lieu"), exist_ok=True)
    return subprocess.Popen(["/usr/sbin/taskpolicy", "-b", "/usr/bin/nice", "-n", "20", "/usr/bin/sandbox-exec", "-D", "CHO=" + os.path.realpath(GOC),
        "-D", "LOOP=" + os.path.realpath(duong_dan.lay("loop_retouch")), "-D", "DULIEU=" + os.path.realpath(duong_dan.lay("du_lieu_retouch")),
        "-f", os.path.join(GOC, "long.sb"), py, os.path.join(GOC, ten), *a], env=env, start_new_session=True,
        stdout=open(os.path.join(GOC, "viec.log"), "a"), stderr=subprocess.STDOUT)
def lam(ten, *a, py=None):
    p, t = lenh(ten, *a, py=py), time.time()
    try:
        while p.poll() is None:
            time.sleep(2); b = ban(1)
            if not b and time.time() - t > 1800: b = "quá 30 phút"
            if b: log(f"NHƯỜNG: {b} -> dừng {ten} {' '.join(a)}"); return "nhuong" if "30 phút" not in b else "loi"
        return "xong" if p.returncode == 0 else "loi"
    finally:
        if p.poll() is None: os.killpg(p.pid, signal.SIGKILL); p.wait()
def cho(het):
    tu, cu = None, None
    while time.time() < het:
        b = ban()
        if b != cu and (b or cu is not None): log("chờ: " + b if b else "Loop rảnh, đếm giờ"); 
        cu = b
        tu = None if b else (tu or time.time())
        if tu and time.time() - tu >= RANH: return True
        time.sleep(15)
    return False
def main():
    if sys.argv[1:] == ["xem"]: print(ban() or "rảnh", "| xong", len(glob.glob(os.path.join(GOC, "ket_qua", "??.json"))), "/ 20"); return 0
    k = open(os.path.join(GOC, ".khoa"), "w")
    try: fcntl.flock(k, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("đã có một lượt đang chạy"); return 1
    het = time.time() + 3600 * float(sys.argv[1] if len(sys.argv) > 1 else 12); hong = {}
    while True:
        viec = [("chep.py",)] if not os.path.exists(os.path.join(GOC, "ban_sao", "XONG")) else \
            [("sua.py", str(i)) for i in range(1, 21) if not os.path.exists(os.path.join(GOC, "ket_qua", f"{i:02d}.json")) and hong.get(str(i), 0) < 2]
        if not viec: break
        if not cho(het): log("hết giờ chờ, Loop vẫn bận"); return 3
        for w in viec:
            kq = lam(*w, py=sys.executable if w[0] == "chep.py" else None); log(" ".join(w) + " -> " + kq)
            if kq == "nhuong": break
            if kq == "loi":
                hong[w[-1]] = hong.get(w[-1], 0) + 1
                if w[0] == "chep.py" and hong[w[-1]] >= 2: return 2
    log("XONG HẾT, lỗi: " + str([x for x, n in hong.items() if n >= 2])); return 0
if __name__ == "__main__": sys.exit(main())
