"""Aplikasi Flask untuk form survei dan rekap panitia.

Dua form, masing-masing dengan rekap sendiri:

Survei Kebiasaan Keuangan
- GET  /                      form survei (public/index.html)
- GET  /dashboard             halaman rekap panitia (butuh token)
- POST /api/submit            {id, k}; k = 0 merah, 1 kuning, 2 hijau
- GET  /api/stats             jumlah per warna (header x-dashboard-token)
- POST /api/reset             kosongkan rekap (header x-dashboard-token)

Know Yourself as an Investor
- GET  /investor              form (public/investor.html)
- GET  /investor/dashboard    halaman rekap panitia (butuh token)
- POST /api/investor/submit   {id, fh, tol, cap, prof, know, rev} (hanya kategori hasil)
- GET  /api/investor/stats    jumlah per kategori (header x-dashboard-token)
- POST /api/investor/reset    kosongkan rekap (header x-dashboard-token)

Bersama
- GET  /api/ping              dipakai form untuk mengecek rekap aktif

Yang disimpan hanya kode acak dan kategori hasil. Tidak ada nama, tidak ada
jawaban per pertanyaan, dan tidak ada teks bebas.

Pengaturan lewat environment variable (jangan ditulis di kode):
- DASHBOARD_TOKEN       wajib untuk membuka /api/stats, /api/reset dan versi
                        investor-nya. Kalau kosong, semuanya ditolak (503).
- DATA_FILE             lokasi file rekap survei keuangan
                        (default: hasil_rekap.json di folder app).
- INVESTOR_DATA_FILE    lokasi file rekap investor (default: hasil_investor.json
                        di folder yang sama dengan DATA_FILE).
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
INVESTOR_FILE = os.environ.get("INVESTOR_DATA_FILE") or os.path.join(
    os.path.dirname(DATA_FILE), "hasil_investor.json")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
MAX_ENTRIES = 20000
# rentang nilai tiap kategori pada rekap investor (3 = belum lengkap atau belum diketahui)
INV_FIELDS = {"fh": 3, "tol": 3, "cap": 3, "prof": 3, "know": 3, "rev": 1}

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 2048


@contextmanager
def locked(path):
    """Kunci file supaya beberapa proses tidak saling menimpa data."""
    with open(path + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def valid_survey(v):
    return type(v) is int and v in (0, 1, 2)


def valid_investor(v):
    return (isinstance(v, dict) and set(v) == set(INV_FIELDS)
            and all(type(v[k]) is int and 0 <= v[k] <= m for k, m in INV_FIELDS.items()))


def load(path, valid):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return {k: v for k, v in d.items() if ID_RE.match(k) and valid(v)}
    except Exception:
        return {}


def save(path, d):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, path)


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


@app.get("/investor")
def investor():
    return send_from_directory(PUBLIC, "investor.html")


@app.get("/investor/dashboard")
def investor_dashboard():
    return send_from_directory(PUBLIC, "investor_dashboard.html")


@app.get("/favicon.ico")
def favicon():
    return "", 204


@app.get("/api/ping")
def ping():
    return jsonify(ok=True)


# ---------- Survei Kebiasaan Keuangan ----------

@app.post("/api/submit")
def submit():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Data tidak valid."), 400
    cid, k = body.get("id"), body.get("k")
    if not isinstance(cid, str) or not ID_RE.match(cid) or type(k) is not int or k not in (0, 1, 2):
        return jsonify(error="Data tidak valid."), 400
    with locked(DATA_FILE):
        d = load(DATA_FILE, valid_survey)
        if cid not in d and len(d) >= MAX_ENTRIES:
            return jsonify(error="Rekap penuh."), 429
        d[cid] = k  # kirim ulang dari perangkat yang sama menimpa, tidak menambah
        save(DATA_FILE, d)
    return jsonify(ok=True)


@app.get("/api/stats")
def stats():
    denied = authorized()
    if denied:
        return denied
    with locked(DATA_FILE):
        d = load(DATA_FILE, valid_survey)
    c = [0, 0, 0]
    for v in d.values():
        c[v] += 1
    return jsonify(total=sum(c), merah=c[0], kuning=c[1], hijau=c[2])


@app.post("/api/reset")
def reset():
    denied = authorized()
    if denied:
        return denied
    with locked(DATA_FILE):
        save(DATA_FILE, {})
    return jsonify(ok=True)


# ---------- Know Yourself as an Investor ----------

@app.post("/api/investor/submit")
def investor_submit():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Data tidak valid."), 400
    cid = body.get("id")
    if not isinstance(cid, str) or not ID_RE.match(cid):
        return jsonify(error="Data tidak valid."), 400
    rec = {k: body.get(k) for k in INV_FIELDS}
    if not valid_investor(rec) or set(body) != set(INV_FIELDS) | {"id"}:
        return jsonify(error="Data tidak valid."), 400
    with locked(INVESTOR_FILE):
        d = load(INVESTOR_FILE, valid_investor)
        if cid not in d and len(d) >= MAX_ENTRIES:
            return jsonify(error="Rekap penuh."), 429
        d[cid] = rec
        save(INVESTOR_FILE, d)
    return jsonify(ok=True)


@app.get("/api/investor/stats")
def investor_stats():
    denied = authorized()
    if denied:
        return denied
    with locked(INVESTOR_FILE):
        d = load(INVESTOR_FILE, valid_investor)
    out = {k: [0, 0, 0, 0] for k in ("fh", "tol", "cap", "prof", "know")}
    review = 0
    for v in d.values():
        for k in out:
            out[k][v[k]] += 1
        review += v["rev"]
    return jsonify(total=len(d), review=review, **out)


@app.post("/api/investor/reset")
def investor_reset():
    denied = authorized()
    if denied:
        return denied
    with locked(INVESTOR_FILE):
        save(INVESTOR_FILE, {})
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
