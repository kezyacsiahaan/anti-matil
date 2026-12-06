# ANTI MATIL — Group Project Workload & Schedule Balancer

Aplikasi web ringan untuk membagi beban kerja tugas kelompok secara objektif dan menyelaraskan jadwal rapat tim, dibangun **hanya menggunakan Python standard library (`http.server`) dan HTML/CSS internal** tanpa framework eksternal.

## Cara Menjalankan

Aplikasi utama adalah **workspace multi-user** (`web_workspace.py`):

```bash
python3 web_workspace.py
```

Lalu buka `http://127.0.0.1:8000`, daftar akun, dan buat atau gabung project.

*(Port dapat diubah lewat environment variable, misalnya `PORT=8080 python3 web_workspace.py`.)*

Antarmuka lama (single-group) masih tersedia lewat `python3 app.py`. Jangan jalankan keduanya pada port yang sama.

## Tampilan & Navigasi (redesign)

| Area | Halaman | Isi |
| --- | --- | --- |
| Publik | `/`, `/login`, `/register` | Landing page, login, dan daftar (dengan tombol tampilkan password) |
| Personal | `/` (Dashboard) | Sapaan, quick actions, tugas saya per deadline, progres, jadwal hari ini, rapat mendatang, deadline project |
| Personal | `/projects` | Kartu project (mata kuliah, deadline, avatar anggota, progres, status) + modal buat/gabung project |
| Personal | `/my-tasks` | Semua tugas milikmu, dikelompokkan Terlambat / 7 hari ke depan / Nanti / Selesai |
| Personal | `/calendar` | Kalender mingguan Senin–Minggu bergaya grid waktu, warna per kategori, klik area kosong untuk menambah, peringatan bentrok |
| Personal | `/settings` | Nama tampilan dan kapasitas jam per minggu |
| Project | `/p/<id>` | Overview, Tasks (board), Members, Fairness, Schedule, Discussion, Peer Review |

Pesan sukses tampil sebagai notifikasi (toast), kesalahan tampil sebagai halaman error yang jelas dengan tombol kembali.

## Fitur Antarmuka Lama (`app.py`)

1. **Dashboard (`/`)**
   - Ringkasan progres tugas (`To Do`, `In Progress`, `Done`).
   - Grafik batang HTML/CSS perbandingan **Estimasi Jam vs Skor Beban Kerja** per anggota (`Skor = Durasi Jam × Bobot Kesulitan`: Easy `1.0x`, Medium `1.5x`, Hard `2.0x`).
   - Progress bar **Persentase Kapasitas Mingguan Terpakai** dan deteksi status (`Overload`, `Seimbang`, `Underload`).
   - **Rekomendasi Redistribusi Tugas Otomatis** lengkap dengan tombol terapkan 1 klik.
2. **Tracker Tugas (`/tracker`)**
   - Manajemen anggota & kapasitas jam luang mingguan.
   - Form tambah tugas (nama tugas, PIC, estimasi jam, tingkat kesulitan, deadline).
   - Daftar tugas dengan filter status/PIC, tombol ubah status (`To Do`, `In Progress`, `Done`), dan ubah PIC.
   - Aksi **Auto-Balance** untuk menyarankan atau memindahkan tugas ke anggota yang masih memiliki kapasitas dan meningkatkan pemerataan.
3. **Banding Jadwal (`/jadwal`)**
   - Matriks mingguan (hari × slot waktu) untuk menandai jadwal free masing-masing anggota.
   - Heatmap ketersediaan tim dan rekomendasi otomatis hari & jam saat paling banyak anggota kosong.
4. **Peer Review (`/review`)**
   - Form penilaian antaranggota (aspek **Kontribusi**, **Komunikasi**, dan **Ketepatan Waktu**, skala 1–5 + catatan).
   - **Rekap Kontribusi Akhir** yang menggabungkan `60%` skor Peer Review dan `40%` skor penyelesaian tugas tepat waktu.

## Struktur File

**Workspace multi-user (utama)**
- `web_workspace.py`: HTTP server, routing GET/POST, autentikasi, sesi, CSRF, validasi input.
- `workspace.py`: database SQLite, hash password (PBKDF2), kalender, dan pencocokan jadwal.
- `logic.py`: perhitungan skor beban, kapasitas, Jain's Fairness Index, Auto-Balance, dan peer review.
- `pages.py`: satu fungsi Python per halaman (mis. `dashboard_page`, `calendar_page`, `fairness_tab`).
- `ui.py`: komponen design system (ikon SVG, tombol, kartu, badge, avatar, modal, layout).
- `static/workspace.css`: design system (warna, tipografi, spacing, komponen, responsif).
- `static/app.js`: JavaScript kecil tanpa library untuk modal, toggle password, toast, menu mobile, dan peringatan bentrok jadwal. Semua form tetap terkirim lewat POST biasa.

**Antarmuka lama (single-group)**
- `app.py`: HTTP server lama; kelas handler dasarnya juga dipakai ulang oleh `web_workspace.py`.
- `storage.py`: penyimpanan `data.json` + data demo awal.
- `views.py`, `templates/`, `static/style.css`, `static/mascot.js`: tampilan antarmuka lama.

## Design System

- **Warna**: aksen lavender `#7C6BD6`, latar off-white `#FAFAF8`, teks charcoal `#1F2329`, hijau lembut `#4E9F76` untuk status positif, ditambah kuning dan merah lembut untuk peringatan. Semua warna didefinisikan sebagai CSS variable di bagian atas `workspace.css`.
- **Tipografi**: Inter (Google Fonts), dengan fallback font sistem jika offline.
- **Komponen**: dibuat di `ui.py` agar konsisten. Contoh: `ui.badge('Selesai', 'success')`, `ui.card(judul, isi)`.
- **Aksesibilitas**: focus ring yang terlihat, skip link, label pada semua input, `aria-current` pada navigasi, kontras teks AA, dan dukungan `prefers-reduced-motion`.
- **Keamanan tampilan**: semua teks dari pengguna di-escape lewat `ui.e()`.

## Fairness Analytics & Capacity-Aware Auto-Balance

- Kapasitas waktu = estimasi jam tugas aktif / kapasitas mingguan × 100%; skor berbobot tetap terpisah. Tugas Done tetap tercatat sebagai riwayat.
- Jain's Fairness Index = 100 × (Σ rasio)² / (n × Σ rasio²), dengan rasio = skor aktif / kapasitas anggota. Tanpa beban aktif, indeks tidak tersedia. Nilai 100 berarti pemerataan relatif, bukan jaminan kapasitas cukup.
- Auto-Balance mengevaluasi setiap tugas To Do dan setiap calon penerima. Kandidat harus muat dalam kapasitas penerima dan tidak menurunkan fairness; prioritas pengurangan jam overload, lalu peningkatan fairness. In Progress dan Done tidak dipindahkan otomatis. Mode optimasi menerapkan maksimal lima langkah greedy, bukan jaminan optimum global.
- Kapasitas menggunakan semua tugas aktif, tidak dibatasi minggu deadline; durasi merupakan estimasi, bukan waktu tersisa terukur. Ambang fairness 70/90 dan rasio 75%/125% merupakan heuristik aplikasi.

### Pengujian

```bash
python3 -m unittest discover -v
```

## Multi-user workspace

Register separate accounts, create a project, share its invitation code from Team, and join from another account. Each project has isolated tasks, discussions, fairness analysis, peer reviews and members. The owner can edit/delete tasks, apply a proposed redistribution, and book meetings. Assignees can update their own task status; all project members can add tasks and submit reviews. A peer review is an editable evaluation per reviewer/reviewee pair, not a definitive judgement of an individual.

My Calendar supports weekly recurring and one-time activities, Monday–Sunday, with conflict checks. Each user confirms availability for the selected week; unconfirmed members are not assumed free. The matcher searches 30-minute start intervals from 07:00 to 22:00, checks the same people across the entire requested duration, and displays free/busy counts without exposing private event titles. Booking a fully available slot writes a meeting to all member calendars. Capacity in Settings is a manually set weekly allowance **per project**, not automatically calculated from the calendar or other projects.

SQLite stores accounts (PBKDF2 password hashes), sessions, memberships, project state and calendars in `workspace.sqlite3`, excluded from Git. The previous `data.json` is not imported or modified. For a demonstration, create fresh accounts. The local server is educational, not production-ready: no email verification, password reset, login rate limiting or deployment automation. For access from different devices use a shared server with HTTPS, set `ANTI_MATIL_SECURE_COOKIE=1`, and configure `ANTI_MATIL_HOST` and `PORT` as needed. Do not expose the development HTTP server directly to the public internet.

Discussion messages store their send time (`created_at`). Older messages created before this field existed are shown without a time. Changing your display name in Settings also updates your name on existing tasks, reviews and messages.

Tests: `python3 -m unittest discover -v`.
