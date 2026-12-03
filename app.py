import streamlit as st
import pandas as pd

# Konfigurasi halaman
st.set_page_config(
    page_title="GroupWork Balance — ANTI MATIL",
    page_icon="⚖️",
    layout="wide"
)

# Inisialisasi Session State (penyimpanan data sementara)
if "members" not in st.session_state:
    st.session_state.members = []
if "tasks" not in st.session_state:
    st.session_state.tasks = []
if "schedules" not in st.session_state:
    st.session_state.schedules = {}  # {nama: ["Senin Pagi", ...]}
if "reviews" not in st.session_state:
    st.session_state.reviews = []

# Pilihan slot jadwal untuk fitur Banding Jadwal
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
SESI = ["Pagi (08-12)", "Siang (12-16)", "Sore (16-19)", "Malam (19-22)"]
ALL_SLOTS = [f"{h} - {s}" for h in HARI for s in SESI]

# --- SIDEBAR ---
with st.sidebar:
    st.title("⚖️ ANTI MATIL")
    st.caption("GroupWork Balance — Detektor Pembagian Tugas Tidak Adil")
    st.divider()

    # Tombol isi data contoh buat demo cepat
    if st.button("🚀 Isi Data Contoh (Demo)", use_container_width=True):
        st.session_state.members = ["Andi", "Budi", "Citra", "Dina"]
        st.session_state.tasks = [
            {"Tugas": "Riset & Cari Referensi", "PIC": "Andi", "Durasi (Jam)": 4.0, "Kesulitan (1-5)": 3, "Skor Beban": 12.0},
            {"Tugas": "Bikin Slide Presentasi", "PIC": "Andi", "Durasi (Jam)": 3.0, "Kesulitan (1-5)": 2, "Skor Beban": 6.0},
            {"Tugas": "Ngoding Fitur Utama", "PIC": "Andi", "Durasi (Jam)": 6.0, "Kesulitan (1-5)": 5, "Skor Beban": 30.0},
            {"Tugas": "Bikin Laporan Bab 1-2", "PIC": "Budi", "Durasi (Jam)": 2.5, "Kesulitan (1-5)": 2, "Skor Beban": 5.0},
            {"Tugas": "Desain UI / Mockup", "PIC": "Citra", "Durasi (Jam)": 4.0, "Kesulitan (1-5)": 3, "Skor Beban": 12.0},
            {"Tugas": "Edit Video Demo", "PIC": "Dina", "Durasi (Jam)": 3.0, "Kesulitan (1-5)": 3, "Skor Beban": 9.0},
        ]
        st.session_state.schedules = {
            "Andi": ["Selasa - Malam (19-22)", "Kamis - Sore (16-19)", "Sabtu - Pagi (08-12)"],
            "Budi": ["Selasa - Malam (19-22)", "Jumat - Siang (12-16)", "Sabtu - Pagi (08-12)"],
            "Citra": ["Selasa - Malam (19-22)", "Kamis - Sore (16-19)"],
            "Dina": ["Selasa - Malam (19-22)", "Sabtu - Pagi (08-12)"]
        }
        st.session_state.reviews = [
            {"Penilai": "Budi", "Dinilai": "Andi", "Skor (1-5)": 5, "Catatan": "Sangat aktif dan inisiatif"},
            {"Penilai": "Citra", "Dinilai": "Budi", "Skor (1-5)": 3, "Catatan": "Perlu lebih responsif di grup"},
        ]
        st.success("Data contoh berhasil dimuat!")

    if st.button("🗑️ Reset Semua Data", use_container_width=True):
        st.session_state.members = []
        st.session_state.tasks = []
        st.session_state.schedules = {}
        st.session_state.reviews = []
        st.rerun()

# --- HEADER UTAMA ---
st.title("⚖️ GroupWork Balance (ANTI MATIL)")
st.write("Hitung beban kerja kelompok secara objektif berdasarkan **durasi**, **tingkat kesulitan**, **jadwal free**, dan **peer review**.")

# --- TAB NAVIGASI ---
tab1, tab2, tab3, tab4 = st.tabs([
    "1️⃣ Anggota & Tugas",
    "2️⃣ Dashboard & Redistribusi",
    "3️⃣ Banding Jadwal",
    "4️⃣ Peer Review"
])

# ==========================================
# TAB 1: INPUT ANGGOTA & TUGAS
# ==========================================
with tab1:
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("Tambah Anggota")
        with st.form("form_anggota", clear_on_submit=True):
            nama_baru = st.text_input("Nama Anggota")
            submit_anggota = st.form_submit_button("Tambah Anggota")
            if submit_anggota:
                nama_clean = nama_baru.strip()
                if nama_clean and nama_clean not in st.session_state.members:
                    st.session_state.members.append(nama_clean)
                    st.session_state.schedules[nama_clean] = []
                    st.success(f"{nama_clean} ditambahkan!")
                elif nama_clean in st.session_state.members:
                    st.warning("Nama sudah ada di daftar.")

        if st.session_state.members:
            st.write("**Daftar Anggota Saat Ini:**")
            for idx, m in enumerate(st.session_state.members, 1):
                st.write(f"{idx}. {m}")
        else:
            st.info("Belum ada anggota. Tambahkan dulu atau klik 'Isi Data Contoh' di sidebar.")

    with col2:
        st.subheader("Tambah Tugas")
        if not st.session_state.members:
            st.warning("Tambahkan minimal 1 anggota dulu di sebelah kiri.")
        else:
            with st.form("form_tugas", clear_on_submit=True):
                nama_tugas = st.text_input("Nama Tugas")
                pic = st.selectbox("Penanggung Jawab (PIC)", st.session_state.members)
                c1, c2 = st.columns(2)
                durasi = c1.number_input("Estimasi Durasi (Jam)", min_value=0.5, max_value=50.0, value=2.0, step=0.5)
                kesulitan = c2.slider("Tingkat Kesulitan (1 = Mudah, 5 = Sangat Sulit)", 1, 5, 3)

                submit_tugas = st.form_submit_button("Simpan Tugas")
                if submit_tugas and nama_tugas.strip():
                    skor = round(durasi * kesulitan, 1)
                    st.session_state.tasks.append({
                        "Tugas": nama_tugas.strip(),
                        "PIC": pic,
                        "Durasi (Jam)": durasi,
                        "Kesulitan (1-5)": kesulitan,
                        "Skor Beban": skor
                    })
                    st.success(f"Tugas '{nama_tugas}' ditambahkan (Skor Beban: {skor})")

        if st.session_state.tasks:
            st.write("**Daftar Tugas:**")
            df_tasks = pd.DataFrame(st.session_state.tasks)
            st.dataframe(df_tasks, use_container_width=True, hide_index=True)

# ==========================================
# TAB 2: DASHBOARD BEBAN KERJA & REDISTRIBUSI
# ==========================================
with tab2:
    st.subheader("📊 Analisis Beban Kerja")
    st.caption("Rumus Skor Beban = Estimasi Durasi (Jam) × Tingkat Kesulitan (1–5)")

    if not st.session_state.members or not st.session_state.tasks:
        st.info("Masukkan anggota dan tugas terlebih dahulu di Tab 1.")
    else:
        df_tasks = pd.DataFrame(st.session_state.tasks)

        # Hitung total beban per anggota (termasuk yang belum punya tugas)
        workload_data = []
        for m in st.session_state.members:
            m_tasks = df_tasks[df_tasks["PIC"] == m]
            total_skor = m_tasks["Skor Beban"].sum()
            total_jam = m_tasks["Durasi (Jam)"].sum()
            jumlah_tugas = len(m_tasks)
            workload_data.append({
                "Anggota": m,
                "Jumlah Tugas": jumlah_tugas,
                "Total Jam": total_jam,
                "Total Skor Beban": total_skor
            })

        df_work = pd.DataFrame(workload_data)
        rata_rata = df_work["Total Skor Beban"].mean()

        # Tentukan status beban kerja (ambang batas ±25% dari rata-rata)
        def cek_status(skor):
            if rata_rata == 0:
                return "Seimbang"
            if skor > rata_rata * 1.25:
                return "🔴 Overload"
            elif skor < rata_rata * 0.75:
                return "🟡 Underload"
            return "🟢 Seimbang"

        df_work["Status"] = df_work["Total Skor Beban"].apply(cek_status)

        # Metrik ringkas
        m1, m2, m3 = st.columns(3)
        m1.metric("Rata-rata Skor Beban", f"{rata_rata:.1f}")
        m2.metric("Beban Tertinggi", f"{df_work['Total Skor Beban'].max():.1f}")
        m3.metric("Beban Terendah", f"{df_work['Total Skor Beban'].min():.1f}")

        # Grafik & Tabel
        c_chart, c_table = st.columns([1.2, 1])
        with c_chart:
            st.bar_chart(df_work.set_index("Anggota")["Total Skor Beban"])
        with c_table:
            st.dataframe(df_work, use_container_width=True, hide_index=True)

        # Rekomendasi Redistribusi Tugas
        st.divider()
        st.subheader("💡 Rekomendasi Redistribusi Tugas")

        overload_df = df_work[df_work["Status"] == "🔴 Overload"].sort_values("Total Skor Beban", ascending=False)
        underload_df = df_work[df_work["Status"] == "🟡 Underload"].sort_values("Total Skor Beban", ascending=True)

        if overload_df.empty:
            st.success("Pembagian tugas kelompok kalian sudah cukup adil! Tidak ada anggota yang overload.")
        else:
            pemberi = overload_df.iloc[0]["Anggota"]
            penerima = underload_df.iloc[0]["Anggota"] if not underload_df.empty else df_work.sort_values("Total Skor Beban").iloc[0]["Anggota"]

            # Cari tugas dari pemberi yang paling cocok dipindahkan
            tugas_pemberi = df_tasks[df_tasks["PIC"] == pemberi].sort_values("Skor Beban")
            if not tugas_pemberi.empty:
                tugas_saran = tugas_pemberi.iloc[0]
                st.warning(
                    f"**{pemberi}** saat ini mengalami **Overload**. "
                    f"Disarankan memindahkan tugas **\"{tugas_saran['Tugas']}\"** "
                    f"(Skor: {tugas_saran['Skor Beban']}) dari **{pemberi}** ke **{penerima}**."
                )

                if st.button(f"✅ Terapkan Saran: Pindahkan '{tugas_saran['Tugas']}' ke {penerima}"):
                    for t in st.session_state.tasks:
                        if t["Tugas"] == tugas_saran["Tugas"] and t["PIC"] == pemberi:
                            t["PIC"] = penerima
                            break
                    st.success("Tugas berhasil dipindahkan!")
                    st.rerun()

# ==========================================
# TAB 3: BANDING JADWAL (CARI WAKTU FREE)
# ==========================================
with tab3:
    st.subheader("📅 Banding Jadwal Anggota")
    st.write("Pilih waktu **free** masing-masing anggota untuk menemukan jadwal rapat yang cocok untuk semua orang.")

    if not st.session_state.members:
        st.info("Tambahkan anggota terlebih dahulu di Tab 1.")
    else:
        selected_member = st.selectbox("Pilih Anggota untuk Atur Jadwal Free", st.session_state.members)
        current_slots = st.session_state.schedules.get(selected_member, [])

        new_slots = st.multiselect(
            f"Waktu free untuk {selected_member}:",
            options=ALL_SLOTS,
            default=current_slots
        )

        if st.button("Simpan Jadwal Free"):
            st.session_state.schedules[selected_member] = new_slots
            st.success(f"Jadwal free {selected_member} tersimpan!")

        st.divider()
        st.subheader("🎯 Rekomendasi Waktu Rapat Bareng")

        # Hitung berapa orang yang free di setiap slot
        slot_counts = {}
        for slot in ALL_SLOTS:
            yang_bisa = [m for m in st.session_state.members if slot in st.session_state.schedules.get(m, [])]
            if yang_bisa:
                slot_counts[slot] = yang_bisa

        if not slot_counts:
            st.info("Belum ada jadwal free yang diisi.")
        else:
            total_anggota = len(st.session_state.members)
            cocok_semua = [s for s, orang in slot_counts.items() if len(orang) == total_anggota]

            if cocok_semua:
                st.success(f"**Semua anggota ({total_anggota}/{total_anggota}) bisa di jadwal ini:**")
                for s in cocok_semua:
                    st.write(f"- ✅ **{s}**")
            else:
                st.warning("Belum ada jadwal di mana 100% anggota bisa bersamaan. Berikut opsi terbaik:")

            # Tabel rekap semua slot yang terisi
            rekap_jadwal = [
                {
                    "Slot Waktu": s,
                    "Jumlah Bisa": f"{len(orang)}/{total_anggota}",
                    "Anggota yang Free": ", ".join(orang)
                }
                for s, orang in sorted(slot_counts.items(), key=lambda x: len(x[1]), reverse=True)
            ]
            st.dataframe(pd.DataFrame(rekap_jadwal), use_container_width=True, hide_index=True)

# ==========================================
# TAB 4: PEER REVIEW
# ==========================================
with tab4:
    st.subheader("⭐ Peer Review Kontribusi Anggota")

    if len(st.session_state.members) < 2:
        st.info("Butuh minimal 2 anggota untuk melakukan Peer Review.")
    else:
        with st.form("form_review", clear_on_submit=True):
            c1, c2 = st.columns(2)
            penilai = c1.selectbox("Nama Kamu (Penilai)", st.session_state.members)
            dinilai = c2.selectbox("Anggota yang Dinilai", [m for m in st.session_state.members if m != penilai])
            skor_review = st.slider("Skor Kontribusi & Kerja Sama (1 = Kurang, 5 = Sangat Baik)", 1, 5, 4)
            catatan = st.text_area("Catatan / Masukan Singkat")

            if st.form_submit_button("Kirim Peer Review"):
                st.session_state.reviews.append({
                    "Penilai": penilai,
                    "Dinilai": dinilai,
                    "Skor (1-5)": skor_review,
                    "Catatan": catatan.strip() if catatan.strip() else "-"
                })
                st.success(f"Review untuk {dinilai} berhasil disimpan!")

        if st.session_state.reviews:
            st.divider()
            df_rev = pd.DataFrame(st.session_state.reviews)

            # Ringkasan rata-rata skor per anggota
            st.write("**Rata-rata Skor Peer Review:**")
            avg_rev = df_rev.groupby("Dinilai", as_index=False)["Skor (1-5)"].mean().round(2)
            avg_rev.columns = ["Anggota", "Rata-rata Skor (1-5)"]
            st.dataframe(avg_rev, use_container_width=True, hide_index=True)

            st.write("**Detail Semua Review:**")
            st.dataframe(df_rev, use_container_width=True, hide_index=True)