#!/bin/zsh
# Bấm đúp để bật máy sửa chạy liên tục (tự lấy yêu cầu từ trang, giữ Mac không ngủ).
# Cần: trang đang chạy, MAY SUA/cau_hinh.json đã có khoá, ổ SAMSUNG DO đã cắm. Dừng: Ctrl + C.
cd "$(dirname "$0")" || exit 1
exec caffeinate -i "$HOME/.venvs/trang-khach/bin/python" may_sua.py
