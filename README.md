# Survei Kebiasaan Keuangan

Survei anonim untuk seminar financial literacy. Peserta mengisi form dan langsung melihat hasil Merah/Kuning/Hijau. Panitia hanya melihat jumlah per warna lewat `/dashboard`.

Yang disimpan di server hanya kode acak dan warna hasil. Tidak ada nama dan tidak ada jawaban per pertanyaan.

## Isi repo

- `app.py` : server Flask (form, API, dashboard)
- `public/index.html` : form survei (penilaian warna dihitung di perangkat peserta)
- `public/dashboard.html` : halaman rekap panitia
- `public/investor.html` : form Know Yourself as an Investor (20 pertanyaan, hasil dihitung di perangkat peserta)
- `public/investor_dashboard.html` : rekap panitia untuk form investor
- `wsgi_pythonanywhere.py` : contoh berkas WSGI untuk PythonAnywhere

## Alamat

| Halaman | Alamat |
|---|---|
| Survei Kebiasaan Keuangan | `/` |
| Rekap survei keuangan | `/dashboard` |
| Know Yourself as an Investor | `/investor` |
| Rekap investor | `/investor/dashboard` |

Kedua rekap memakai token yang sama dan disimpan di berkas terpisah (`hasil_rekap.json` dan `hasil_investor.json`). Kosongkan rekap masing-masing dari dashboard-nya.

## Token panitia

`DASHBOARD_TOKEN` diatur sebagai environment variable di tempat hosting. Jangan ditulis di kode atau di GitHub. Kalau belum diatur, dashboard menolak semua permintaan.

## Deploy di PythonAnywhere (gratis, data tidak hilang saat server restart)

1. Daftar akun gratis di pythonanywhere.com.
2. Buka tab **Consoles**, mulai **Bash**, lalu jalankan:
   ```
   git clone https://github.com/tamaraacyntia/survei_keuangan_surveyor
   cd survei_keuangan_surveyor
   pip install --user -r requirements.txt
   ```
   Kalau repo privat, gunakan token akses GitHub saat diminta password.
3. Buka tab **Web**, pilih **Add a new web app**, pilih **Manual configuration**, lalu pilih versi Python 3.10 atau lebih baru.
4. Di bagian **Code**, klik berkas WSGI configuration. Hapus isinya, lalu salin isi `wsgi_pythonanywhere.py` dari repo ini. Ganti `NAMA_USER` dan isi `DASHBOARD_TOKEN` dengan token pilihanmu. Simpan.
5. Klik **Reload** di tab Web.
6. Alamat peserta: `https://NAMA_USER.pythonanywhere.com/`. Alamat panitia: `https://NAMA_USER.pythonanywhere.com/dashboard`.

Akun gratis perlu diperpanjang dengan menekan tombol di tab Web setiap beberapa bulan. Tidak masalah untuk seminar sekali jalan.

## Menjalankan di komputer sendiri

```
pip install -r requirements.txt
DASHBOARD_TOKEN=isi-token python app.py
```

Buka `http://localhost:8000/`.

## Sebelum hari seminar

1. Isi survei sendiri dari HP, lalu cek angkanya muncul di `/dashboard`.
2. Tekan **Kosongkan rekap** supaya hitungan mulai dari 0.
3. Tes dari jaringan kantor atau tempat acara. Kalau alamat diblokir, peserta bisa memakai data seluler.
