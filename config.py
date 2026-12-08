"""
config.py - Konfigurasi Aplikasi
==================================
Berisi semua konfigurasi path, model, dan parameter
untuk aplikasi Closed-Set Recognition Web.

Semua konfigurasi terpusat di sini agar mudah
diubah tanpa menyentuh kode logika.
"""

import os

# ──────────────────────────────────────────────────────────
# PATH KONFIGURASI
# ──────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Direktori utama
MODELS_DIR = os.path.join(BASE_DIR, 'models')
DATABASE_DIR = os.path.join(BASE_DIR, 'database')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')
UPLOADS_DIR = os.path.join(BASE_DIR, 'uploads')

# Path database
DATABASE_PATH = os.path.join(DATABASE_DIR, 'users.db')

# ──────────────────────────────────────────────────────────
# MODEL KONFIGURASI
# ──────────────────────────────────────────────────────────

# Mode model yang digunakan:
#   True  = Gunakan OpenVINO (kecepatan maksimal untuk CPU)
#   False = Gunakan PyTorch (.pt) biasa (untuk perbandingan kecepatan)
USE_OPENVINO = False

# Nama file model YOLOv8 (default)
FACE_MODEL_FILENAME = 'model wajah 20 orang v1.pt'
PLATE_MODEL_FILENAME = 'model plat nomer 20 orang v1.pt'

# Nama direktori model OpenVINO
FACE_OPENVINO_DIRNAME = 'wajah v8_openvino_model'
PLATE_OPENVINO_DIRNAME = 'plat nomer v8_openvino_model'

# Path lengkap model
FACE_OPENVINO_PATH = os.path.join(MODELS_DIR, FACE_OPENVINO_DIRNAME)
PLATE_OPENVINO_PATH = os.path.join(MODELS_DIR, PLATE_OPENVINO_DIRNAME)

# Logika pemilihan model berdasarkan flag USE_OPENVINO
if USE_OPENVINO and os.path.isdir(FACE_OPENVINO_PATH):
    FACE_MODEL_PATH = FACE_OPENVINO_PATH
else:
    FACE_MODEL_PATH = os.path.join(MODELS_DIR, FACE_MODEL_FILENAME)

if USE_OPENVINO and os.path.isdir(PLATE_OPENVINO_PATH):
    PLATE_MODEL_PATH = PLATE_OPENVINO_PATH
else:
    PLATE_MODEL_PATH = os.path.join(MODELS_DIR, PLATE_MODEL_FILENAME)

# ──────────────────────────────────────────────────────────
# FLASK KONFIGURASI
# ──────────────────────────────────────────────────────────

SECRET_KEY = os.urandom(24)
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload

# Upload file extensions yang diizinkan
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'webp'}

# ──────────────────────────────────────────────────────────
# ADMIN LOGIN
# ──────────────────────────────────────────────────────────

# Default admin credentials
# Ubah saat deployment
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

# ──────────────────────────────────────────────────────────
# YOLOv8 INFERENCE KONFIGURASI
# ──────────────────────────────────────────────────────────

# Confidence threshold untuk deteksi
CONFIDENCE_THRESHOLD = 0.25

# Image size untuk inferensi
INFERENCE_IMG_SIZE = 640

# ──────────────────────────────────────────────────────────
# SISTEM
# ──────────────────────────────────────────────────────────

# Versi aplikasi
APP_VERSION = '1.0.0'
APP_NAME = 'Closed-Set Recognition System'

# Flask server
HOST = '127.0.0.1'
PORT = 5000
DEBUG = True
