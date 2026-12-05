"""Chép bản sao Loop vào ban_sao/ (ổ trong). Chạy trong chốt nhường Loop."""
import glob, json, os, shutil, sys
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(GOC))
import duong_dan
L, B = os.path.join(duong_dan.lay("loop_retouch"), "loop_retouch"), os.path.join(GOC, "ban_sao")
def c(a, b):
    if os.path.exists(b) and os.path.getsize(b) == os.path.getsize(a): return
    os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copyfile(a, b + ".tam"); os.replace(b + ".tam", b)
ds = [f for f in glob.glob(L + "/*") if os.path.isfile(f) and not os.path.basename(f).startswith("GFPGAN")]
for t in ("mau_raw", "mau_ai", "ICC", "NHAN DIEN", "CLIP"):
    ds += [f for f in glob.glob(os.path.join(glob.escape(L), t, "**"), recursive=True) if os.path.isfile(f)]
for v in json.load(open(os.path.join(GOC, "viec.json"))):
    ds += glob.glob(glob.escape(os.path.join(L, "CAI SAN", v["ts"]["lut"][:-5])) + ".*")
    if v["ts"].get("cd_tep"): ds.append(os.path.join(L, "CAI SAN", v["ts"]["cd_tep"]))
for f in ds: c(f, os.path.join(B, os.path.relpath(f, L)))
open(os.path.join(B, "XONG"), "w").write("ok"); print("chép", len(ds), "tệp")
