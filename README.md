# SPARKO-CV — Sistem Keamanan Parkir Otomatis Berbasis Computer Vision

> **Perancangan Sistem Keamanan Parkir Otomatis Berbasis *Dual-Model* YOLOv8 Paralel dengan Pendekatan *Closed-Set Multimodal Recognition* untuk Deteksi Plat Nomor dan Verifikasi Wajah**

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.1-000000?logo=flask&logoColor=white)
![YOLOv8](https://img.shields.io/badge/Ultralytics-YOLOv8-111F68)
![OpenVINO](https://img.shields.io/badge/Intel-OpenVINO-0071C5?logo=intel&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite3%20(WAL)-003B57?logo=sqlite&logoColor=white)

---

## 📌 Deskripsi Proyek

**SPARKO-CV** (*Sistem Parkir Otomatis Berbasis Computer Vision*) adalah aplikasi keamanan parkir berbasis web yang mengimplementasikan autentikasi visual dua faktor (*two-factor visual verification*) melalui pengenalan **wajah pengendara** dan **plat nomor kendaraan** dari satu citra input tunggal.

Menggunakan paradigma **Closed-Set Object Recognition** berbasis dua model **YOLOv8** yang dieksekusi secara paralel, sistem mendeteksi sekaligus mengklasifikasikan identitas wajah serta plat nomor (20 entitas terdaftar), kemudian melakukan pencocokan relasional (*cross-matching*) terhadap basis data SQLite untuk memvalidasi kecocokan pemilik dan kendaraannya secara *real-time*.

---

## ✨ Nilai Keterbaruan (*Novelty*)

1. **Verifikasi Silang Multimodal (*Dual-Biometric & Vehicle Cross-Matching*) dalam Satu Citra**
   Memvalidasi pasangan relasional `{Wajah, Plat Nomor}` secara simultan. Akses parkir hanya berstatus **VALID** apabila identitas wajah pengemudi cocok dengan pemilik sah plat nomor yang terdaftar di basis data.
2. **Pendekatan *End-to-End Closed-Set Recognition* Tanpa Pipeline OCR Bertingkat**
   Mengeliminasi *pipeline* berlapis tradisional (*Plate Detection → Cropping → Character Segmentation → OCR*) serta ekstraksi *face embedding* terpisah yang berat di CPU. Kedua modalitas disatukan menjadi *Direct Multi-Class Detection* berbasis YOLOv8 (`task='detect'`), memangkas latensi komputasi dan meminimalkan kegagalan baca akibat variasi kondisi pencahayaan atau sudut plat.
3. **Inferensi Paralel Teroptimasi pada Perangkat CPU (*Low-Resource Edge Optimization*)**
   - **Multithreaded Parallel Inference**: Eksekusi konkuren kedua model YOLOv8 menggunakan `ThreadPoolExecutor` dengan satu kali *in-memory image preloading* (`cv2.imread`).
   - **CPU Thread Contention Control**: Pembatasan *thread* tingkat kernel (`torch.set_num_threads(2)`, `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2`, `OV_CPU_INFERENCE_NUM_THREADS=2`).
   - **Startup Dummy Tensor Warm-up**: Alokasi awal memori tensor dan pemanasan *execution kernel* saat *startup* untuk menghilangkan *cold-start delay* pada verifikasi pertama.
4. **Diagnostik Visual Independen (*Granular Mismatch Feedback*)**
   Mendeteksi letak ketidaksesuaian secara spesifik (`matched`, `face_mismatch`, `plate_mismatch`, `mismatch`, atau `not_registered`) dan merender anotasi *bounding box* adaptif (**Biru** untuk wajah valid, **Oranye** untuk plat nomor valid, serta **Merah + tanda silang diagonal** pada entitas yang tidak cocok).

---

## 🏗️ Arsitektur & Spesifikasi Teknis

```mermaid
flowchart LR
    A["Input Citra Pengendara"] --> B["In-Memory Image Preload (OpenCV)"]
    B --> C["Worker 1: YOLOv8 Face Model"]
    B --> D["Worker 2: YOLOv8 Plate Model"]
    C --> E["Cross-Matching Verifier"]
    D --> E
    F[("SQLite3 WAL (users.db)")] <--> E
    E --> G["Visual BBox Annotator & Audit Log (CSV)"]
```

| Komponen | Teknologi & Konfigurasi |
| :--- | :--- |
| **Bahasa Pemrograman** | Python 3.10, HTML5 (Jinja2), CSS3, Vanilla JavaScript (ES6+), SQL |
| **Web Framework** | Flask 3.1.1 (Modular Blueprints Architecture & Session Auth) |
| **Model AI & CV** | Dual Ultralytics YOLOv8 (`imgsz=640`, `conf_threshold=0.25`), PyTorch, OpenCV, NumPy |
| **Akselerasi CPU** | PyTorch Native `.pt` & dukungan Intel OpenVINO (`>=2023.0.0`) |
| **Database** | SQLite 3 dengan mode `PRAGMA journal_mode=WAL` (Native `sqlite3` Data Access Layer) |

---

## 📂 Struktur Direktori

```text
├── app.py                        # Entry point aplikasi Flask & inisialisasi komponen
├── config.py                     # Konfigurasi terpusat (model, threshold, server, kredensial)
├── requirements.txt              # Daftar dependensi Python
├── CARA PENGGUNAAN WEBSITE.md    # Panduan operasional lengkap pengguna
├── models/                       # Bobot model YOLOv8 terlatih (20 kelas entitas)
│   ├── model wajah 20 orang v1.pt
│   └── model plat nomer 20 orang v1.pt
├── database/
│   └── users.db                  # Basis data relasional pemetaan wajah-plat & log riwayat
├── routes/                       # Flask Blueprints (dashboard, verification, history, users)
├── utils/                        # Modul inti (detector, verifier, database, logger)
├── templates/                    # Template antarmuka HTML (Jinja2)
└── static/                       # Aset CSS, JavaScript, dan logo aplikasi
```

---

## 🚀 Instalasi & Cara Menjalankan

### 1. Clone Repository
```bash
git clone https://github.com/muhamadarunda/sistem-keamanan-parkir-otomatis-berbasis-computer-vision.git
cd sistem-keamanan-parkir-otomatis-berbasis-computer-vision
```

### 2. Buat & Aktifkan Virtual Environment
```bash
# Windows (PowerShell / CMD)
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Instal Dependensi
```bash
pip install -r requirements.txt
```

### 4. Jalankan Server Aplikasi
```bash
python app.py
```
Buka browser dan akses **`http://127.0.0.1:5000`**.

> **Kredensial Login Default Administrator:**
> - **Username:** `admin`
> - **Password:** `admin123`
> *(Dapat disesuaikan melalui file `config.py`)*

---

## 🖥️ Fitur Antarmuka Sistem

- **Dashboard (`/dashboard`)** — Pemantauan metrik verifikasi harian (*Masuk*, *Keluar*, *Valid*, *Ditolak*), status kesiapan kedua model YOLOv8, dan jumlah entitas terdaftar.
- **Verifikasi Masuk & Keluar (`/verification`)** — Unggah gambar atau tangkap kamera secara langsung, dilengkapi visualisasi *bounding box*, persentase *confidence score*, rincian tahapan pemrosesan (*step-by-step*), serta latensi inferensi dalam milidetik (`ms`).
- **Data Pengguna (`/users`)** — Daftar pemetaan identitas pengguna terdaftar (`face_class` ↔ `plate_class`).
- **Riwayat & Audit Log (`/history`)** — Pencatatan seluruh aktivitas verifikasi lengkap dengan fitur penyaringan, penghapusan terjadwal, dan **ekspor laporan CSV**.

---

## 📄 Dokumentasi Tambahan

Panduan lengkap penggunaan antarmuka dan penanganan masalah (*troubleshooting*) tersedia pada dokumen [CARA PENGGUNAAN WEBSITE.md](CARA%20PENGGUNAAN%20WEBSITE.md).
