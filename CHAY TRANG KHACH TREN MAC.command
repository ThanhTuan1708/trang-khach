#!/bin/bash
# =====================================================================================
#  CHẠY TRANG KHÁCH TRÊN MÁY MAC  (bấm đúp tệp này)
#  Máy Mac thành máy chủ: máy chủ Python (cổng 8100, chỉ nghe trong máy)
#  + đường hầm Cloudflare cho địa chỉ https công khai.
#  Tắt trang: đóng cửa sổ Terminal này hoặc bấm Ctrl + C.
#  Lần đầu: tự tạo môi trường Python + tải cloudflared (cần Internet, vài phút).
# =====================================================================================
set -u
export LANG="${LANG:-en_US.UTF-8}" PYTHONIOENCODING=utf-8 PYTHONUNBUFFERED=1

GOC="$(cd "$(dirname "$0")" && pwd)"          # thư mục TRANG KHACH trên ổ (vd /Volumes/FLYCAM/...)
TRANG="$GOC/TRANG"
DL="${TK_DU_LIEU:-$GOC/DU_LIEU}"               # dữ liệu (ảnh đã nhập, cơ sở dữ liệu). Mã tải từ GitHub thì trỏ vào ổ:
                                                #   TK_DU_LIEU="/Volumes/FLYCAM/2 CONG CU SU KIEN/CHIA SE QR/TRANG KHACH/DU_LIEU"
VENV="$HOME/.venvs/trang-khach"                 # để ở ổ máy Mac: ổ exFAT không tạo được môi trường Python
BIN="$HOME/.local/bin"
CONG="${TK_CONG:-8100}"
NK="$DL/may_chu_nhat_ky.txt"                    # nhật ký máy chủ (dòng mật khẩu trang quản lý nằm ở đây)
DH="$DL/duong_ham_nhat_ky.txt"
LINK="$DL/link_hien_tai.txt"
MC=""; CFP=""; CAF=""

dung_lai() { echo; read -r -p "Bấm Enter để đóng cửa sổ…" _; exit 1; }

echo "=============================================="
echo "  TRANG KHÁCH · máy Mac làm máy chủ"
echo "  Mã:      $GOC"
echo "  Dữ liệu: $DL"
echo "=============================================="

if [ ! -f "$TRANG/may_chu.py" ]; then
  echo "Không thấy TRANG/may_chu.py cạnh tệp này. Tệp phải nằm trong thư mục TRANG KHACH."; dung_lai
fi
if [ ! -f "$DL/trang_khach.sqlite3" ]; then
  echo "! Chưa có dữ liệu ở: $DL"
  echo "  Đang dùng ổ FLYCAM thì chạy tệp .command NẰM TRÊN Ổ, hoặc đặt TK_DU_LIEU trỏ vào DU_LIEU trên ổ."
  echo "  Không có ổ: trang chạy với dữ liệu MỚI (trống), mật khẩu quản lý mới in trong nhật ký."
  mkdir -p "$DL" || dung_lai
fi

# ---------- 1. Python 3.9+ ----------
PY=""
for p in /opt/homebrew/bin/python3 /usr/local/bin/python3 \
         /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /usr/bin/python3; do
  if [ -x "$p" ] && "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then PY="$p"; break; fi
done
if [ -z "$PY" ]; then
  echo "Máy chưa có Python 3.9 trở lên."
  echo "Cài bản cho macOS ở https://www.python.org/downloads/macos/ (hoặc: xcode-select --install) rồi bấm đúp lại."
  dung_lai
fi
echo "[1/5] Python: $("$PY" --version 2>&1)  ($PY)"

# ---------- 2. Môi trường riêng + thư viện ----------
if [ ! -x "$VENV/bin/python" ]; then
  echo "      Tạo môi trường Python lần đầu: $VENV"
  mkdir -p "$(dirname "$VENV")"
  "$PY" -m venv "$VENV" || { echo "Không tạo được môi trường Python."; dung_lai; }
fi
PYV="$VENV/bin/python"
if ! "$PYV" -c 'import PIL' >/dev/null 2>&1; then
  echo "      Cài Pillow (xử lý ảnh)…"
  "$PYV" -m pip install --quiet --upgrade pip
  "$PYV" -m pip install --quiet Pillow || { echo "Cài Pillow lỗi: kiểm tra Internet rồi thử lại."; dung_lai; }
fi
if ! "$PYV" -c 'import numpy, cv2' >/dev/null 2>&1; then
  echo "      Cài numpy + OpenCV (tìm ảnh bằng khuôn mặt)…"
  "$PYV" -m pip install --quiet numpy opencv-python-headless \
    || echo "      ! Cài OpenCV lỗi: trang vẫn chạy, chỉ tắt tìm bằng khuôn mặt."
fi
echo "[2/5] Thư viện: sẵn sàng"

# ---------- 3. cloudflared (đường hầm) ----------
CF="$(command -v cloudflared 2>/dev/null || true)"
[ -z "$CF" ] && [ -x "$BIN/cloudflared" ] && CF="$BIN/cloudflared"
if [ -z "$CF" ]; then
  case "$(uname -m)" in arm64) GOI="cloudflared-darwin-arm64.tgz" ;; *) GOI="cloudflared-darwin-amd64.tgz" ;; esac
  echo "      Tải cloudflared từ trang phát hành chính thức github.com/cloudflare/cloudflared ($GOI)…"
  mkdir -p "$BIN"; TAM="$(mktemp -d)"
  if curl -fsSL -o "$TAM/cf.tgz" "https://github.com/cloudflare/cloudflared/releases/latest/download/$GOI" \
     && tar -xzf "$TAM/cf.tgz" -C "$TAM" && [ -f "$TAM/cloudflared" ]; then
    # chỉ dùng nếu đúng chữ ký số của Cloudflare
    if codesign --verify --strict "$TAM/cloudflared" >/dev/null 2>&1 \
       && codesign -dv --verbose=2 "$TAM/cloudflared" 2>&1 | grep -q "Authority=Developer ID Application: Cloudflare"; then
      mv "$TAM/cloudflared" "$BIN/cloudflared"; chmod +x "$BIN/cloudflared"; CF="$BIN/cloudflared"
    else
      echo "      ! cloudflared tải về KHÔNG có chữ ký Cloudflare: không dùng."
    fi
  fi
  rm -rf "$TAM"
fi
if [ -z "$CF" ]; then
  echo "Không có cloudflared. Có Homebrew thì chạy:  brew install cloudflared   rồi bấm đúp lại."; dung_lai
fi
echo "[3/5] Đường hầm: $("$CF" --version 2>&1 | head -1)"

# ---------- 4. Máy chủ trang khách ----------
"$PYV" "$GOC/duong_dan.py" sua </dev/null >/dev/null 2>&1 || true     # trang web studio: đổi E:\... sang /Volumes/...
if curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$CONG/"; then
  echo "Cổng $CONG đang có chương trình khác (có thể trang đã mở ở cửa sổ khác). Đóng nó rồi bấm đúp lại."; dung_lai
fi
don_dep() {
  trap - EXIT INT TERM HUP
  echo; echo "Đang tắt trang khách…"
  for p in $CFP $MC $CAF; do kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  echo "Đã tắt. Link cũ không dùng được nữa."
}
trap don_dep EXIT
trap 'exit 0' INT TERM HUP

echo "---- $(date '+%Y-%m-%d %H:%M:%S') · khởi động trên Mac ($(hostname -s)) ----" >> "$NK"
( cd "$TRANG" && exec "$PYV" may_chu.py --nghe 127.0.0.1 --cong "$CONG" --du-lieu "$DL" >> "$NK" 2>&1 ) &
MC=$!
caffeinate -ims -w "$MC" &                     # không cho Mac ngủ khi đang làm máy chủ
CAF=$!
SAN=""
for _ in $(seq 1 60); do
  if curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$CONG/quan-ly"; then SAN=1; break; fi
  kill -0 "$MC" 2>/dev/null || break
  sleep 1
done
if [ -z "$SAN" ]; then
  echo "Máy chủ không chạy được. Cuối nhật ký:"; tail -n 25 "$NK" | grep -v "Mật khẩu"; dung_lai
fi
echo "[4/5] Máy chủ: http://127.0.0.1:$CONG  (nhật ký: DU_LIEU/may_chu_nhat_ky.txt)"

# ---------- 5. Đường hầm Cloudflare ----------
: > "$DH"
"$CF" tunnel --no-autoupdate --url "http://127.0.0.1:$CONG" >> "$DH" 2>&1 &
CFP=$!
URL=""
for _ in $(seq 1 60); do
  URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$DH" | head -1)"
  [ -n "$URL" ] && break
  kill -0 "$CFP" 2>/dev/null || break
  sleep 1
done
if [ -z "$URL" ]; then
  echo "Không mở được đường hầm. Cuối nhật ký:"; tail -n 15 "$DH"; dung_lai
fi
echo "[5/5] Địa chỉ công khai: $URL"

# ---------- Link gửi khách (ghi cả vào DU_LIEU/link_hien_tai.txt) ----------
"$PYV" - "$DL/trang_khach.sqlite3" "$URL" <<'PY' | tee "$LINK"
import sqlite3, sys, time
db, url = sys.argv[1], sys.argv[2]
c = sqlite3.connect(db)
print()
print("================ LINK (đổi mỗi lần chạy lại) ================")
print("Mở lúc:", time.strftime("%Y-%m-%d %H:%M"))
print("Trang quản lý studio:  %s/quan-ly" % url)
for i, co_dau, chu_re, ngay, ma_c, ma_k in c.execute(
        "SELECT id, co_dau, chu_re, ngay, ma_cdcr, ma_khach FROM du_an ORDER BY id"):
    print()
    print("Dự án %d · %s & %s %s" % (i, co_dau or "?", chu_re or "?", ("· " + ngay) if ngay else ""))
    print("  Cô dâu chú rể:  %s/c/%s" % (url, ma_c))
    print("  Khách mời:      %s/k/%s" % (url, ma_k))
print("=============================================================")
PY
echo
echo "Mật khẩu trang quản lý: dòng 'Mật khẩu' trong DU_LIEU/may_chu_nhat_ky.txt"
echo "  (quên thì tạo mới: đóng cửa sổ này, rồi chạy  \"$PYV\" \"$TRANG/may_chu.py\" --doi-mat-khau)"
echo
echo "ĐANG CHẠY. Giữ cửa sổ này mở, Mac cắm sạc, KHÔNG gập máy (gập máy là Mac ngủ, trang tắt)."
echo "Tắt trang: Ctrl + C hoặc đóng cửa sổ."

# giữ cửa sổ; một trong hai chương trình dừng thì báo
while kill -0 "$MC" 2>/dev/null && kill -0 "$CFP" 2>/dev/null; do sleep 5; done
kill -0 "$MC" 2>/dev/null || { echo "! Máy chủ đã dừng. Cuối nhật ký:"; tail -n 20 "$NK" | grep -v "Mật khẩu"; }
kill -0 "$CFP" 2>/dev/null || { echo "! Đường hầm đã dừng. Cuối nhật ký:"; tail -n 10 "$DH"; }
read -r -p "Bấm Enter để đóng…" _
