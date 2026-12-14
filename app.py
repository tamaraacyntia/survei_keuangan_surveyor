"""Survei Kebiasaan Keuangan: aplikasi Flask untuk form dan rekap panitia.

- GET  /                 form survei (public/index.html)
- GET  /dashboard        halaman rekap panitia (butuh token)
- GET  /api/ping         dipakai form untuk mengecek rekap aktif
- POST /api/submit       peserta mengirim {id, k}; k = 0 merah, 1 kuning, 2 hijau
- GET  /api/stats        jumlah per warna (header x-dashboard-token)
- POST /api/reset        kosongkan rekap (header x-dashboard-token)

Yang disimpan hanya kode acak dan warna hasil. Tidak ada nama dan tidak ada
jawaban per pertanyaan.

Pengaturan lewat environment variable (jangan ditulis di kode):
- DASHBOARD_TOKEN  wajib untuk membuka /api/stats dan /api/reset.
                   Kalau kosong, keduanya ditolak (503).
- DATA_FILE        lokasi file rekap (default: hasil_rekap.json di folder app).
"""
import fcntl
import hmac
import json
import os
import re
from contextlib import contextmanager

from flask import Flask, jsonify, request, send_from_directory

BASE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(BASE, "public")
DATA_FILE = os.environ.get("DATA_FILE") or os.path.join(BASE, "hasil_rekap.json")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
MAX_ENTRIES = 20000

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 2048


@contextmanager
def locked():
    """Kunci file supaya beberapa proses tidak saling menimpa data."""
    with open(DATA_FILE + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def load():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            d = json.load(f)
        return {k: v for k, v in d.items()
                if ID_RE.match(k) and type(v) is int and v in (0, 1, 2)}
    except Exception:
        return {}


def save(d):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, DATA_FILE)


def authorized():
    """None kalau boleh, atau (respons, kode) kalau ditolak."""
    token = os.environ.get("DASHBOARD_TOKEN", "")
    if not token:
        return jsonify(error="Token dashboard belum diatur di server."), 503
    given = request.headers.get("x-dashboard-token", "")
    if not hmac.compare_digest(given.encode(), token.encode()):
        return jsonify(error="Token salah."), 401
    return None


@app.after_request
def no_store(resp):
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/")
def index():
    return send_from_directory(PUBLIC, "index.html")


@app.get("/dashboard")
def dashboard():
    return send_from_directory(PUBLIC, "dashboard.html")


@app.get("/api/ping")
def ping():
    return jsonify(ok=True)


@app.post("/api/submit")
def submit():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Data tidak valid."), 400
    cid, k = body.get("id"), body.get("k")
    if not isinstance(cid, str) or not ID_RE.match(cid) or type(k) is not int or k not in (0, 1, 2):
        return jsonify(error="Data tidak valid."), 400
    with locked():
        d = load()
        if cid not in d and len(d) >= MAX_ENTRIES:
            return jsonify(error="Rekap penuh."), 429
        d[cid] = k  # kirim ulang dari perangkat yang sama menimpa, tidak menambah
        save(d)
    return jsonify(ok=True)


@app.get("/api/stats")
def stats():
    denied = authorized()
    if denied:
        return denied
    with locked():
        d = load()
    c = [0, 0, 0]
    for v in d.values():
        c[v] += 1
    return jsonify(total=sum(c), merah=c[0], kuning=c[1], hijau=c[2])


@app.post("/api/reset")
def reset():
    denied = authorized()
    if denied:
        return denied
    with locked():
        save({})
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
