# ANTI MATIL — Group Project Workload & Schedule Balancer

Aplikasi web ringan untuk membagi beban kerja tugas kelompok secara objektif dan menyelaraskan jadwal rapat tim, dibangun **hanya menggunakan Python standard library (`http.server`) dan HTML/CSS internal** tanpa framework eksternal.

## Cara Menjalankan

```bash
python3 app.py
```

Lalu buka browser dan akses:
- `http://127.0.0.1:8000`

*(Port dapat diubah lewat environment variable, misalnya `PORT=8080 python3 app.py`.)*

## Fitur Utama

1. **Dashboard (`/`)**
   - Ringkasan progres tugas (`To Do`, `In Progress`, `Done`).
   - Grafik batang HTML/CSS perbandingan **Estimasi Jam vs Skor Beban Kerja** per anggota (`Skor = Durasi Jam × Bobot Kesulitan`: Easy `1.0x`, Medium `1.5x`, Hard `2.0x`).
   - Progress bar **Persentase Kapasitas Mingguan Terpakai** dan deteksi status (`Overload`, `Seimbang`, `Underload`).
   - **Rekomendasi Redistribusi Tugas Otomatis** lengkap dengan tombol terapkan 1 klik.
2. **Tracker Tugas (`/tracker`)**
   - Manajemen anggota & kapasitas jam luang mingguan.
   - Form tambah tugas (nama tugas, PIC, estimasi jam, tingkat kesulitan, deadline).
   - Daftar tugas dengan filter status/PIC, tombol ubah status (`To Do`, `In Progress`, `Done`), dan ubah PIC.
   - Aksi **Auto-Balance** untuk menyarankan atau memindahkan tugas ke anggota dengan skor beban terendah.
3. **Banding Jadwal (`/jadwal`)**
   - Matriks mingguan (hari × slot waktu) untuk menandai jadwal free masing-masing anggota.
   - Heatmap ketersediaan tim dan rekomendasi otomatis hari & jam saat paling banyak anggota kosong.
4. **Peer Review (`/review`)**
   - Form penilaian antaranggota (aspek **Kontribusi**, **Komunikasi**, dan **Ketepatan Waktu**, skala 1–5 + catatan).
   - **Rekap Kontribusi Akhir** yang menggabungkan `60%` skor Peer Review dan `40%` skor penyelesaian tugas tepat waktu.

## Struktur File

- `app.py` — HTTP server (`http.server`), routing GET/POST, dan static file serving.
- `storage.py` — Penyimpanan data persisten ke file lokal `data.json` + data demo awal.
- `logic.py` — Logika perhitungan skor beban, kapasitas, redistribusi/auto-balance, timetable mingguan, dan peer review.
- `views.py` — Renderer template HTML dari folder `templates/`.
- `templates/` — File HTML (`layout.html`, `dashboard.html`, `tracker.html`, `jadwal.html`, `review.html`).
- `static/style.css` — Stylesheet editorial-playful dan animasi Pure CSS.
- `data.json` — File penyimpanan data JSON (otomatis dibuat saat pertama kali dijalankan).
