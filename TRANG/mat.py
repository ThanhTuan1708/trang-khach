# -*- coding: utf-8 -*-
"""TÌM ẢNH BẰNG KHUÔN MẶT cho trang khách (cách làm chép từ ../../he-thong/tim_mat.py, đã chạy thật ở tiệc).

- Quét dần ảnh xem (bản giao) của mọi dự án, ghi nhớ "dấu vân mặt" (YuNet phát hiện + SFace nhận dạng, OpenCV).
  Chỉ mục mỗi dự án: DU_LIEU/da<số>/mat.npz (numpy, KHÔNG pickle). Dữ liệu mặt chỉ nằm trong DU_LIEU của studio.
- Ảnh khách gửi (selfie / ảnh có sẵn / khung hình quét camera) chỉ nằm trong bộ nhớ lúc so, KHÔNG lưu xuống ổ.
- Thiếu opencv / numpy / mô hình: may_chu.py tự tắt tìm mặt (nút quét ẩn), các phần khác vẫn chạy.
Cần: pip install opencv-python-headless numpy (KHÔNG dùng venv của Loop)."""
import os
import threading
import time

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")     # OpenCV 5 in cảnh báo vô hại mỗi lần nạp mô hình
import cv2              # noqa: E402
import numpy as np      # noqa: E402

GOC = os.path.dirname(os.path.abspath(__file__))
MO_HINH = os.path.join(GOC, "mo-hinh")
CANH_QUET = 1600          # thu ảnh về cạnh dài 1600 px trước khi tìm mặt
MAT_NHO_NHAT = 28         # mặt hẹp hơn 28 px (sau khi thu) = người ở quá xa
DIEM_MAT = 0.8            # độ tin cậy tối thiểu khi quét ảnh album (mặt nhỏ, ở xa)
DIEM_MAT_TO = 0.6         # mặt to rõ: nhận dễ hơn (kính râm, kính loá)
MAT_TO = 80
DIEM_SELFIE = 0.5         # ảnh khách gửi: nhận mặt dễ hơn
CHON_TOI_DA = 8           # ảnh nhiều người: cho chọn trong tối đa 8 mặt to nhất
# Độ giống (cosine SFace), đo trên ảnh nhóm thật ở công cụ QR: cùng người 0.82–0.97, khác người có lúc 0.41
NGUONG = 0.45             # dưới mức này không hiện
CHAC_CHAN = 0.55          # từ mức này: "Ảnh có bạn"; 0.45–0.55: "Có thể có bạn"
GOI_Y, GOI_Y_TOI_DA = 0.38, 12   # tìm được ít (< 3 ảnh): thêm gợi ý 0.38–0.45 (người đeo kính...)
TOI_DA_KQ = 200
NGHI_GIUA_ANH = 0.03      # nghỉ giữa 2 ảnh khi quét: nhường máy cho việc khác


def doc_anh(du_lieu):
    """bytes -> ảnh BGR (trong bộ nhớ)."""
    return cv2.imdecode(np.frombuffer(du_lieu, np.uint8), cv2.IMREAD_COLOR)


def doc_tep(p):
    """Đọc ảnh theo đường dẫn (an toàn cả với đường dẫn có dấu trên Windows)."""
    try:
        return cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
    except (OSError, ValueError):
        return None


class BoMat:
    def __init__(self):
        cv2.setNumThreads(1)
        det = os.path.join(MO_HINH, "face_detection_yunet_2023mar.onnx")
        rec = os.path.join(MO_HINH, "face_recognition_sface_2021dec.onnx")
        if not (os.path.exists(det) and os.path.exists(rec)):
            raise FileNotFoundError("thiếu mô hình trong TRANG/mo-hinh (chép từ he-thong/mo-hinh)")
        self.det = cv2.FaceDetectorYN.create(det, "", (320, 320), min(DIEM_MAT_TO, DIEM_SELFIE), 0.3, 5000)
        self.rec = cv2.FaceRecognizerSF.create(rec, "")

    def _thu(self, img):
        h, w = img.shape[:2]
        s = min(1.0, CANH_QUET / max(h, w))
        if s < 1:
            img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        return img, s

    def _mat(self, img):
        h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        _, mats = self.det.detect(img)
        return [] if mats is None else [f for f in mats if float(f[2]) >= MAT_NHO_NHAT]

    def _vec(self, img, f):
        v = self.rec.feature(self.rec.alignCrop(img, f)).flatten().astype(np.float32)
        return v / (np.linalg.norm(v) + 1e-9)

    def van_mat(self, img):
        """Ảnh album -> danh sách vector khuôn mặt."""
        img, _ = self._thu(img)
        mats = [f for f in self._mat(img) if float(f[14]) >= DIEM_MAT or (float(f[14]) >= DIEM_MAT_TO and float(f[2]) >= MAT_TO)]
        return [self._vec(img, f) for f in mats]

    def phat_hien(self, img):
        """Khung quét camera: chỉ tìm mặt (nhanh), trả [[x, y, w, h, điểm]] theo toạ độ ảnh gửi lên."""
        img, s = self._thu(img)
        mats = [f for f in self._mat(img) if float(f[14]) >= DIEM_SELFIE]
        return [[round(float(v) / s) for v in f[:4]] + [round(float(f[14]), 2)] for f in mats]

    def mat_tim(self, img, chon=None):
        """Ảnh khách gửi -> (vector để tìm, khung các mặt cần khách chọn).
        1 mặt (hoặc 1 mặt to áp đảo): dùng luôn. Nhiều mặt cỡ ngang nhau: trả khung để khách chạm chọn."""
        img, s = self._thu(img)
        mats = [f for f in self._mat(img) if float(f[14]) >= DIEM_SELFIE]
        mats = sorted(mats, key=lambda f: -float(f[2]) * float(f[3]))[:CHON_TOI_DA]
        if not mats:
            return [], None
        if chon is None:
            con_lai = [f for f in mats[1:] if float(f[2]) * float(f[3]) >= 0.35 * float(mats[0][2]) * float(mats[0][3])]
            if con_lai:
                return [], [[round(float(v) / s) for v in f[:4]] for f in mats]
            f = mats[0]
        elif 0 <= chon < len(mats):
            f = mats[chon]
        else:
            return [], None
        mat = self.rec.alignCrop(img, f)
        kq = []
        for m in (mat, cv2.flip(mat, 1)):                 # camera trước hay lật gương: so cả bản lật
            v = self.rec.feature(m).flatten().astype(np.float32)
            kq.append(v / (np.linalg.norm(v) + 1e-9))
        return kq, None


class BoTimMat:
    def __init__(self, kho):
        self.kho = kho
        self.bo = BoMat()
        self.khoa = threading.Lock()          # một bộ nhận diện: quét và tìm không chạy chồng nhau
        self.cm = {}                          # du_an -> {"ids": [], "vec": [], "quet": set(), "mt": (ids, ma trận)}
        self.tt = {}                          # du_an -> {"tong", "da_quet", "so_mat", "dang"}

    # ---------- chỉ mục ----------
    def _tep(self, du_an):
        return self.kho.duong("da%d/mat.npz" % du_an)

    def _chi_muc(self, du_an):
        if du_an not in self.cm:
            c = {"ids": [], "vec": [], "quet": set(), "mt": None}
            try:
                with np.load(self._tep(du_an)) as z:
                    c["ids"], c["vec"] = z["ids"].tolist(), list(z["vec"])
                    c["quet"] = set(z["quet"].tolist())
            except (OSError, ValueError, KeyError):
                pass
            self.cm[du_an] = c
        return self.cm[du_an]

    def _luu(self, du_an):
        c = self.cm[du_an]
        p = self._tep(du_an)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tam", "wb") as f:
            np.savez(f, ids=np.array(c["ids"], np.int64), vec=np.array(c["vec"], np.float32).reshape(-1, 128),
                     quet=np.array(sorted(c["quet"]), np.int64))
        os.replace(p + ".tam", p)

    def quet(self, du_an):
        """Quét các ảnh chưa quét của một dự án (bản giao, ảnh xem 2048 px)."""
        c = self._chi_muc(du_an)
        ds = self.kho.nhieu("SELECT a.id, p.tep_xem FROM anh a JOIN phien_ban p ON p.anh=a.id AND p.so=0 "
                            "WHERE a.du_an=? ORDER BY a.thu_tu", du_an)
        can = [x for x in ds if x["id"] not in c["quet"]]
        tt = self.tt.setdefault(du_an, {})
        tt.update(tong=len(ds), da_quet=len(ds) - len(can), dang=bool(can), so_mat=len(c["ids"]))
        moi = 0
        for x in can:
            img = doc_tep(self.kho.duong(x["tep_xem"]))
            with self.khoa:
                vecs = self.bo.van_mat(img) if img is not None else []
            c["ids"].extend([x["id"]] * len(vecs))
            c["vec"].extend(vecs)
            c["quet"].add(x["id"])
            c["mt"] = None
            moi += 1
            tt.update(da_quet=tt["da_quet"] + 1, so_mat=len(c["ids"]))
            if moi % 20 == 0:
                self._luu(du_an)
            time.sleep(NGHI_GIUA_ANH)
        if moi:
            self._luu(du_an)
        tt["dang"] = False
        return moi

    def bat_dau(self):
        def vong():
            while True:
                try:
                    for d in self.kho.nhieu("SELECT id FROM du_an ORDER BY id DESC"):
                        self.quet(d["id"])
                except Exception as e:
                    print("Tìm mặt: lỗi khi quét:", e, flush=True)
                time.sleep(5)
        threading.Thread(target=vong, daemon=True).start()

    def tinh_trang(self, du_an):
        return dict(self.tt.get(du_an, {}))

    # ---------- tìm ----------
    def kiem(self, du_lieu):
        img = doc_anh(du_lieu)
        if img is None:
            return {"loi": "khong_doc_duoc_anh"}
        with self.khoa:
            mats = self.bo.phat_hien(img)
        return {"mat": mats, "rong": img.shape[1], "cao": img.shape[0]}

    def tim(self, du_an, du_lieu, chon=None):
        img = doc_anh(du_lieu)
        if img is None:
            return {"loi": "khong_doc_duoc_anh"}
        with self.khoa:
            vec, hop = self.bo.mat_tim(img, chon)
        del img
        if hop:
            return {"chon_mat": hop}
        if not vec:
            return {"loi": "khong_thay_mat"}
        c = self._chi_muc(du_an)
        if c["mt"] is None:
            c["mt"] = (np.array(c["ids"], np.int64), np.array(c["vec"], np.float32).reshape(-1, 128))
        ids, mt = c["mt"]
        diem = {}
        if len(ids):
            s = np.max(np.stack([mt @ v for v in vec]), axis=0)       # gốc + lật gương: lấy điểm cao hơn
            for i in np.nonzero(s >= GOI_Y)[0]:
                a = int(ids[i])
                diem[a] = max(diem.get(a, 0.0), float(s[i]))
        tot = sorted(((a, v) for a, v in diem.items() if v >= NGUONG), key=lambda x: -x[1])[:TOI_DA_KQ]
        if len(tot) < 3:
            tot += sorted(((a, v) for a, v in diem.items() if v < NGUONG), key=lambda x: -x[1])[:GOI_Y_TOI_DA]
        tt = self.tt.get(du_an, {})
        return {"ds": [(a, v, v >= CHAC_CHAN) for a, v in tot], "dang_quet": bool(tt.get("dang")),
                "da_quet": tt.get("da_quet", 0), "tong": tt.get("tong", 0)}
