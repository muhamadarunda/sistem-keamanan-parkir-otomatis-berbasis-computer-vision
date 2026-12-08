# 📘 Cara Penggunaan Website Sistem Keamanan Parkir Otomatis (SPARKO-CV)

---

## 1. Tentang Sistem

**SPARKO-CV** (Sistem Parkir Otomatis berbasis Computer Vision) adalah prototype website **Closed-Set Recognition** yang dirancang untuk memverifikasi identitas pengendara di area parkir secara otomatis.

Sistem ini bekerja dengan menggabungkan **dua model YOLOv8** yang masing-masing bertugas mendeteksi:
- **Wajah pengendara** — mengklasifikasikan wajah ke salah satu dari 20 kelas yang sudah di-training.
- **Plat nomor kendaraan** — mengklasifikasikan plat nomor ke salah satu dari 20 kelas yang sudah di-training.

Hasil klasifikasi dari kedua model tersebut kemudian **dicocokkan (matching) terhadap database** yang berisi data mapping antara wajah dan plat nomor yang terdaftar. Jika wajah dan plat nomor yang terdeteksi cocok dengan satu entri user di database, maka status verifikasi adalah **VALID (Diterima)**. Jika tidak cocok, maka statusnya **INVALID (Ditolak)**.

### Teknologi yang Digunakan
| Komponen | Teknologi |
|---|---|
| Backend | Python 3.10 + Flask 3.1.1 |
| Model AI | YOLOv8 (Ultralytics 8.3.145) |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |

---

## 2. Struktur Folder Proyek

```
website utama v1/
├── app.py                    # File utama untuk menjalankan website
├── config.py                 # Konfigurasi sistem (path model, credential, dll.)
├── requirements.txt          # Daftar library Python yang dibutuhkan
│
├── models/                   # Folder model YOLOv8
│   ├── model wajah 20 orang v1.pt       # Model deteksi wajah
│   └── model plat nomer 20 orang v1.pt  # Model deteksi plat nomor
│
├── database/                 # Folder database
│   └── users.db              # Database SQLite (20 user terdaftar)
│
├── routes/                   # Route handler Flask
│   ├── dashboard.py          # Halaman Dashboard
│   ├── history.py            # Halaman Riwayat Verifikasi
│   ├── users.py              # Halaman Daftar User Terdaftar
│   └── verification.py       # Halaman & API Verifikasi
│
├── utils/                    # Modul utilitas
│   ├── detector.py           # Inferensi model YOLOv8
│   ├── verifier.py           # Logika verifikasi (matching face + plate)
│   ├── database.py           # Akses database SQLite
│   └── logger.py             # Logging sistem
│
├── templates/                # Template HTML (Jinja2)
├── static/                   # File statis (CSS, JS, gambar logo)
├── uploads/                  # Folder penyimpanan gambar hasil verifikasi
├── logs/                     # Folder log harian
│
├── sample foto pengendara uji coba/     # ⭐ Sampel gambar untuk uji coba
│   ├── uji lapangan pengendara valid.png
│   └── Uji lapangan pengendara tidak valid.png
│
└── venv/                     # ⭐ Virtual environment (library sudah terinstall)
```

---

## 3. Cara Menjalankan Website

### Prasyarat
- **Python 3.10** sudah terinstall di komputer.
- **Semua library sudah disertakan di dalam folder `venv/`**, sehingga **tidak perlu install ulang** menggunakan `pip install`.

### Langkah-Langkah

**1. Buka Terminal (Command Prompt / PowerShell)**

Arahkan terminal ke folder proyek:
```
cd "d:\KULIAH\semester 8\skripsi\konsep baru\website utama v1"
```

**2. Aktifkan Virtual Environment**

```
venv\Scripts\activate
```

Setelah berhasil, akan muncul tanda `(venv)` di awal baris terminal:
```
(venv) d:\KULIAH\semester 8\skripsi\konsep baru\website utama v1>
```

**3. Jalankan Website**

```
python app.py
```

Tunggu beberapa detik hingga muncul pesan seperti berikut:
```
============================================================
  SPARKO-CV v1.0.0
  Closed-Set Recognition System
============================================================
  Status     : Semua model berhasil dimuat
  Face Model : model wajah 20 orang v1.pt
  Plate Model: model plat nomer 20 orang v1.pt
  Database   : 20 users terdaftar
============================================================
 * Running on http://127.0.0.1:5000
============================================================
```

**4. Buka Browser**

Buka browser (Chrome/Edge/Firefox) dan ketik alamat:
```
http://127.0.0.1:5000
```

**5. Untuk Menghentikan Website**

Tekan `Ctrl + C` di terminal.

---

## 4. Login ke Sistem

Setelah website terbuka di browser, Anda akan diarahkan ke halaman **Login**.

### Kredensial Login
| Field | Nilai |
|---|---|
| **Username** | `admin` |
| **Password** | `admin123` |

> ⚠️ Kredensial ini bersifat default dan dapat diubah di file `config.py` pada baris `ADMIN_USERNAME` dan `ADMIN_PASSWORD`.

---

## 5. Halaman-Halaman Website

Setelah login, Anda dapat mengakses beberapa halaman utama melalui sidebar navigasi:

### 5.1 Dashboard (`/dashboard`)
Menampilkan ringkasan statistik sistem:
- Jumlah total verifikasi hari ini
- Jumlah verifikasi VALID dan INVALID
- Status model (wajah & plat nomor)
- Jumlah user terdaftar di database

### 5.2 Verifikasi (`/verification`)
Halaman utama untuk melakukan proses verifikasi identitas pengendara.

**Cara menggunakan:**
1. Klik tombol **"Upload Gambar"** atau **drag & drop** gambar ke area upload.
2. Pilih gambar pengendara (format: PNG, JPG, JPEG, BMP, WEBP, maksimal 16 MB).
3. Pilih tipe verifikasi: **Masuk** atau **Keluar**.
4. Klik tombol **"Verifikasi"**.
5. Sistem akan menampilkan:
   - Gambar hasil deteksi dengan **bounding box** (kotak pembatas):
     - **Biru** untuk wajah yang cocok (VALID)
     - **Oranye** untuk plat nomor yang cocok (VALID)
     - **Merah + tanda silang (X)** untuk deteksi yang tidak cocok (INVALID)
   - Nama wajah terdeteksi beserta confidence score
   - Plat nomor terdeteksi beserta confidence score
   - Status verifikasi: **VALID** atau **INVALID**
   - Detail langkah-langkah proses verifikasi
   - Total waktu pemrosesan (dalam milidetik)

### 5.3 Riwayat (`/history`)
Menampilkan log seluruh verifikasi yang pernah dilakukan:
- Tanggal & waktu verifikasi
- Prediksi wajah dan plat nomor
- Confidence score masing-masing
- Status verifikasi (VALID/INVALID)
- Waktu pemrosesan
- Dapat di-export ke file **CSV**

### 5.4 Daftar User (`/users`)
Menampilkan 20 user yang terdaftar di database, meliputi:
- Nama lengkap
- Kelas wajah (face_class)
- Kelas plat nomor (plate_class)

### 5.5 Arsitektur Sistem (`/architecture`)
Menampilkan informasi teknis mengenai arsitektur dan alur kerja sistem.

---

## 6. Sampel Gambar untuk Uji Coba

Di dalam folder proyek sudah disediakan **sampel gambar pengendara** yang siap digunakan untuk mencoba sistem verifikasi. Gambar-gambar ini terletak di:

```
sample foto pengendara uji coba/
```

### Isi Folder Sampel:

| No | Nama File | Keterangan |
|---|---|---|
| 1 | `uji lapangan pengendara valid.png` | Foto pengendara yang **terdaftar** di database. Wajah dan plat nomor cocok dengan data di database → Hasil: **VALID** |
| 2 | `Uji lapangan pengendara tidak valid.png` | Foto pengendara yang **tidak cocok** dengan data di database. Wajah dan plat nomor tidak sesuai → Hasil: **INVALID** |

### Cara Menggunakan Sampel:
1. Jalankan website (lihat Bagian 3).
2. Login menggunakan kredensial di atas (lihat Bagian 4).
3. Masuk ke halaman **Verifikasi**.
4. Upload salah satu gambar dari folder `sample foto pengendara uji coba/`.
5. Klik **"Verifikasi"** dan amati hasilnya.

---

## 7. Catatan Penting

- **Library sudah terinstall**: Seluruh library yang dibutuhkan (Flask, Ultralytics YOLOv8, OpenVINO, dll.) sudah tersedia di dalam folder `venv/`. Anda **tidak perlu menjalankan** `pip install -r requirements.txt` selama menggunakan `venv` yang sudah disediakan.
- **Database sudah terisi**: File `database/users.db` sudah berisi data 20 user yang telah terdaftar.
- **Model sudah tersedia**: Kedua model YOLOv8 (`model wajah 20 orang v1.pt` dan `model plat nomer 20 orang v1.pt`) sudah berada di folder `models/`.
- **Pertama kali dijalankan**: Saat pertama kali menjalankan website, sistem akan melakukan **warm-up** pada kedua model. Proses ini memerlukan waktu beberapa detik dan hanya terjadi sekali saat startup.
- **Port default**: Website berjalan di port **5000**. Jika port ini sudah digunakan oleh aplikasi lain, ubah nilai `PORT` di file `config.py`.

---

## 8. Troubleshooting

| Masalah | Solusi |
|---|---|
| `ModuleNotFoundError` saat menjalankan `python app.py` | Pastikan virtual environment sudah diaktifkan (`venv\Scripts\activate`). |
| Website tidak bisa diakses di browser | Pastikan terminal menampilkan `Running on http://127.0.0.1:5000` tanpa error. |
| Gambar tidak terdeteksi (wajah/plat tidak ditemukan) | Pastikan gambar memiliki kualitas cukup baik dan wajah/plat terlihat jelas. |
| Port 5000 sudah digunakan | Ubah nilai `PORT` di `config.py` ke port lain (misalnya 5001). |
