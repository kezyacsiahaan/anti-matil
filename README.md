# ANTI MATIL

### Group Project Workload & Schedule Balancer

**Pembagian tugas lebih adil, jadwal lebih selaras, kolaborasi lebih terarah.**

![Python](https://img.shields.io/badge/Python-Standard%20Library-3776AB)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57)
![Frontend](https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JS-F4A261)

Proyek akhir Dasar-Dasar Pemrograman 1 — Fakultas Ilmu Komputer, Universitas Indonesia.

## 1. Latar Belakang

Dalam tugas kelompok, jumlah tugas yang sama belum tentu mencerminkan beban yang sama. Tingkat kesulitan, durasi pengerjaan, kapasitas waktu, dan jadwal setiap anggota berbeda. Ketimpangan tersebut dapat menyebabkan sebagian anggota kewalahan, sementara anggota lain memiliki beban yang lebih ringan. Koordinasi rapat juga menjadi sulit ketika jadwal kuliah tidak selaras.

ANTI MATIL menggabungkan pengelolaan tugas, analisis pemerataan beban, pencocokan jadwal, dan evaluasi antaranggota dalam satu workspace. Aplikasi membantu tim mengambil keputusan berdasarkan data, tanpa menghilangkan kebutuhan komunikasi dan kesepakatan bersama.

## 2. Fitur Utama

| Fitur | Deskripsi |
| --- | --- |
| Authentication | Registrasi, login, logout, dan sesi pengguna. |
| Multi-project workspace | Membuat dan bergabung dengan beberapa project menggunakan kode undangan. |
| Personal dashboard | Ringkasan tugas pribadi, progres, jadwal, rapat, dan deadline. |
| Task management | Pengelolaan PIC, estimasi durasi, kesulitan, deadline, serta status To Do, In Progress, dan Done. |
| Fairness analytics | Analisis beban berbobot, pemakaian kapasitas, dan Jain's Fairness Index. |
| Advanced Auto-Balance | Rekomendasi perpindahan tugas (1 tugas / ratakan semua) serta Auto-PIC berdasarkan kapasitas dan pemerataan. |
| Barter Tugas | Penawaran tukar tugas sukarela antaranggota dengan persetujuan penerima dan pertukaran PIC otomatis. |
| Personal calendar | Aktivitas rutin mingguan dan aktivitas satu kali, pemeriksaan bentrok, serta konfirmasi ketersediaan. |
| Smart Schedule Matcher | Rekomendasi waktu rapat berdasarkan ketersediaan anggota sepanjang durasi yang dipilih. |
| Meeting booking | Pencatatan rapat yang disepakati ke kalender anggota. |
| Discussion | Ruang diskusi dengan waktu pengiriman pesan. |
| Activity Log | Riwayat kronologis aktivitas project (tugas, status, auto-balance, rapat, diskusi, review). |
| Peer review | Evaluasi kontribusi, komunikasi, dan ketepatan waktu antaranggota. |
| Cungpruy | Maskot kucing interaktif yang menjadi bagian dari identitas visual aplikasi. |

## 3. Keunikan Solusi dan Algoritma

### Weighted Workload

Beban tugas dihitung berdasarkan estimasi waktu dan tingkat kesulitan, bukan hanya jumlah tugas.

$$W_t = h_t \\times d_t$$

| Kesulitan | Bobot |
| --- | ---: |
| Easy | 1.0 |
| Medium | 1.5 |
| Hard | 2.0 |

Sebagai contoh, tugas Hard berdurasi 3 jam memiliki skor beban 6, tetapi tetap menggunakan 3 jam kapasitas waktu. Kedua ukuran ini tidak dipertukarkan.

Persentase pemakaian kapasitas dihitung dengan membandingkan total estimasi jam tugas aktif dengan kapasitas mingguan anggota. Kapasitas ditentukan secara manual per project; tidak otomatis disimpulkan dari kalender.

### Jain's Fairness Index

Untuk anggota ke-i, rasio beban adalah skor tugas aktif dibagi kapasitas anggota. Dengan n anggota dan rasio x, indeks dihitung sebagai berikut:

$$J = 100 \\times \\frac{(\\sum_{i=1}^{n}x_i)^2}{n\\sum_{i=1}^{n}x_i^2}$$

Contoh: rasio beban 1, 1, 1 menghasilkan indeks 100; rasio 2, 1, 0 menghasilkan indeks 60. Semakin tinggi nilai, semakin merata distribusi relatif tersebut. Indeks 100 tidak otomatis berarti seluruh anggota memiliki kapasitas yang cukup. Ketika tidak terdapat beban aktif, indeks tidak ditampilkan sebagai nilai pemerataan.

### Capacity-Aware Auto-Balance

Algoritma menggunakan pendekatan greedy untuk mengevaluasi alternatif perpindahan tugas:

1. Identifikasi beban aktif dan kapasitas setiap anggota.
2. Evaluasi tugas berstatus To Do dan calon penerimanya.
3. Singkirkan alternatif yang melampaui kapasitas penerima atau menurunkan fairness.
4. Prioritaskan pengurangan overload, kemudian peningkatan fairness.
5. Sajikan rekomendasi yang dapat diterapkan oleh pemilik project.

Tugas In Progress dan Done tidak dipindahkan otomatis. Optimasi menggunakan maksimal lima langkah greedy dan tidak menjamin optimum global.

### Smart Schedule Matching

Aplikasi menelusuri kandidat waktu mulai dalam interval 30 menit pada rentang 07.00–22.00. Ketersediaan orang yang sama diperiksa sepanjang durasi rapat, bukan hanya pada awal slot. Anggota yang belum mengonfirmasi ketersediaan tidak dianggap otomatis kosong. Informasi yang dibagikan kepada tim berupa free/busy, bukan judul aktivitas pribadi. Slot yang tersedia untuk seluruh anggota dapat digunakan untuk booking rapat.

## 4. Alur Penggunaan

```mermaid
flowchart TD
    A[Daftar atau login] --> B[Personal dashboard]
    B --> C[Buat atau gabung project]
    C --> D[Kelola tugas dan anggota]
    D --> E[Analisis fairness]
    E --> F[Review rekomendasi Auto-Balance]
    B --> G[Isi kalender pribadi]
    G --> H[Konfirmasi ketersediaan]
    C --> I[Schedule matcher]
    H --> I
    I --> J[Booking rapat]
    C --> K[Diskusi dan peer review]
```

## 5. Identitas Visual dan UI/UX

Pengembangan terbaru mengadaptasi kembali identitas editorial-playful dari desain awal tim ke antarmuka multi-user. Tujuannya adalah mempertahankan karakter ANTI MATIL sekaligus mendukung navigasi dan fitur yang lebih kompleks.

Cungpruy, maskot kucing asli ANTI MATIL, dihadirkan kembali sebagai elemen interaktif. Pengembangan maskot mencakup pelacakan arah kursor oleh mata dan perubahan ekspresi saat diklik.

## 6. Teknologi dan Konsep Pemrograman

| Teknologi / konsep | Penerapan |
| --- | --- |
| Python standard library | Logika aplikasi dan HTTP server menggunakan `http.server`. |
| SQLite | Penyimpanan akun, sesi, project, tugas, dan kalender. |
| HTML, CSS, JavaScript | Rendering antarmuka, styling, dan interaksi pengguna tanpa framework frontend. |
| Modular programming | Pemisahan logika, penyimpanan, routing, halaman, dan komponen UI. |
| Object-oriented programming | Kelas HTTP request handler dan penggunaan kembali handler dasar. |
| Struktur data dan iterasi | Pengolahan daftar anggota, tugas, serta kandidat waktu rapat. |
| Conditional logic | Validasi input, pemeriksaan kapasitas, status tugas, dan otorisasi. |
| Greedy algorithm | Pemilihan alternatif redistribusi tugas secara bertahap. |
| File dan database persistence | SQLite (`workspace.sqlite3`) untuk akun, sesi, project, jadwal, dan activity log. |
| Unit testing | Pengujian logika fairness, workload, workspace, serta desain. |

## 7. Struktur Repository

```text
anti-matil/
├── web_workspace.py       # Entry point aplikasi utama (HTTP server & routing)
├── workspace.py           # Database SQLite, akun, kalender, pencocokan jadwal
├── logic.py               # Fairness, workload, auto-balance, peer review
├── storage.py             # Konstanta domain, generator ID, helper Activity Log
├── pages.py               # Rendering halaman aplikasi
├── ui.py                  # Komponen UI bersama & maskot Cungpruy
├── static/
│   ├── workspace.css      # Stylesheet workspace utama
│   ├── mascot.css         # Styling & animasi maskot Cungpruy
│   ├── app.js             # Interaksi antarmuka utama
│   ├── mascot.js          # Interaksi maskot Cungpruy
│   └── Anti Matil Cat Logo (2).png
├── test_fairness.py
├── test_workload.py
├── test_workspace.py
├── test_design.py
├── requirements.txt
└── README.md
```

## 8. Instalasi dan Cara Menjalankan

Pastikan Python 3 dan Git tersedia pada perangkat.

```bash
git clone https://github.com/kezyacsiahaan/anti-matil.git
cd anti-matil
python3 web_workspace.py
```

Akses [http://127.0.0.1:8000](http://127.0.0.1:8000) melalui browser. Buat akun, buat project baru, atau bergabung menggunakan kode undangan. Untuk mencoba kolaborasi secara lokal, gunakan akun berbeda pada browser atau sesi privat yang berbeda.

Jika port 8000 sedang digunakan, jalankan pada port lain (macOS/Linux):

```bash
PORT=8080 python3 web_workspace.py
```

Kemudian buka `http://127.0.0.1:8080`. Tekan `Ctrl+C` pada terminal untuk menghentikan server.

## 9. Pengujian

Jalankan seluruh automated tests dari root repository:

```bash
python3 -m unittest discover -v
```

| Modul | Fokus pengujian |
| --- | --- |
| `test_fairness.py` | Perhitungan fairness dan kasus batas. |
| `test_workload.py` | Beban kerja, kapasitas, dan redistribusi. |
| `test_workspace.py` | Fungsi workspace multi-user. |
| `test_design.py` | Regression testing desain terbaru. |

Sebelum restorasi desain terakhir, 23 pengujian dilaporkan berhasil. Jalankan kembali suite terbaru untuk memperoleh hasil aktual setelah redesign.

## 10. Privasi, Keamanan, dan Batasan

- Password disimpan dalam bentuk hash PBKDF2; aplikasi menggunakan sesi dan pemeriksaan CSRF.
- Data project dipisahkan berdasarkan membership dan hak akses.
- Database workspace lokal (`workspace.sqlite3`) tidak untuk dimasukkan ke Git.
- Kapasitas mingguan bersifat estimasi manual; seluruh tugas aktif diperhitungkan tanpa pembatasan minggu deadline.
- Fairness dan peer review merupakan alat bantu evaluasi, bukan penilaian mutlak atas kontribusi seseorang.
- Server lokal digunakan untuk pengembangan dan demonstrasi. Akses antarperangkat memerlukan server bersama dan konfigurasi keamanan yang sesuai. Jangan mengekspos development server langsung ke internet.
- Aplikasi belum menyediakan seluruh mekanisme keamanan yang diperlukan untuk penggunaan produksi, seperti verifikasi email dan pemulihan password.

## 11. Pengembangan Selanjutnya

- Deployment dengan HTTPS dan konfigurasi keamanan produksi.
- Integrasi kalender eksternal dan notifikasi deadline.
- Penyempurnaan rekomendasi berdasarkan deadline dan kapasitas lintas project.
- Evaluasi usability dengan pengguna mahasiswa.

## 12. Tim dan Kontribusi

ANTI MATIL dikembangkan secara kolaboratif sebagai proyek akhir DDP1. Identitas visual awal, maskot, fitur dasar, serta pengembangan workspace dan algoritma merupakan bagian dari proses pengembangan tim.

Riwayat pengembangan dapat ditelusuri melalui [Commit History](https://github.com/kezyacsiahaan/anti-matil/commits/main/) dan [Contributors](https://github.com/kezyacsiahaan/anti-matil/graphs/contributors). Penggunaan bantuan AI dalam pengembangan perlu didokumentasikan sesuai ketentuan mata kuliah.

---

**ANTI MATIL — Kolaborasi yang lebih adil dimulai dari pembagian tugas yang lebih terukur.**
