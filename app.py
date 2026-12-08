"""
app.py - SPARKO-CV
=======================================
Sistem Keamanan Parkir Otomatis Berbasis Computer Vision.
Aplikasi Flask utama untuk prototype website
Closed-Set Recognition menggunakan YOLOv8.

Website ini menghubungkan dua model YOLOv8 (Face & Plate)
dengan database mapping untuk verifikasi identitas
pengguna parkir.

Cara menjalankan:
    python app.py

Routes:
    GET  /                → Redirect ke Login
    POST /login           → Proses Login
    GET  /logout          → Logout
    GET  /dashboard       → Dashboard Status Sistem
    GET  /verification    → Halaman Verifikasi
    POST /api/verify      → API: Proses Verifikasi
    GET  /history         → Halaman Riwayat Log
    GET  /api/logs        → API: Daftar Log
    GET  /api/logs/export → API: Export CSV
    GET  /users           → Halaman Daftar User
    GET  /architecture    → Halaman Tentang Sistem
"""

import os
import torch

# Batasi thread PyTorch CPU dan OpenVINO untuk menghindari core contention saat parallel inference
# CPU user memiliki 2 physical cores / 4 threads, jadi 2 thread per model adalah optimal
torch.set_num_threads(2)
os.environ["OV_CPU_INFERENCE_NUM_THREADS"] = "2"
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash,
    send_from_directory
)
from functools import wraps

# Import konfigurasi
import config

# Import modul utilitas
from utils.detector import ModelDetector
from utils.database import DatabaseManager
from utils.verifier import Verifier
from utils.logger import SystemLogger

# Import blueprint routes
from routes.dashboard import dashboard_bp, init_dashboard
from routes.verification import verification_bp, init_verification
from routes.history import history_bp, init_history
from routes.users import users_bp, init_users

# ══════════════════════════════════════════════════════════
# INISIALISASI FLASK APP
# ══════════════════════════════════════════════════════════

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH

# ══════════════════════════════════════════════════════════
# INISIALISASI KOMPONEN
# ══════════════════════════════════════════════════════════

# Pastikan direktori ada
os.makedirs(config.MODELS_DIR, exist_ok=True)
os.makedirs(config.DATABASE_DIR, exist_ok=True)
os.makedirs(config.LOGS_DIR, exist_ok=True)
os.makedirs(config.UPLOADS_DIR, exist_ok=True)

# Inisialisasi logger
logger = SystemLogger(logs_dir=config.LOGS_DIR)

# Inisialisasi model detector
detector = ModelDetector(
    face_model_path=config.FACE_MODEL_PATH,
    plate_model_path=config.PLATE_MODEL_PATH,
    confidence_threshold=config.CONFIDENCE_THRESHOLD,
    img_size=config.INFERENCE_IMG_SIZE
)

# Inisialisasi database manager
db = DatabaseManager(db_path=config.DATABASE_PATH)

# Inisialisasi verifier
verifier = Verifier(
    detector=detector,
    db=db,
    uploads_dir=config.UPLOADS_DIR
)

# ── Startup: Log dan muat model ──
logger.log_startup(
    config.APP_NAME, config.APP_VERSION,
    config.HOST, config.PORT
)

# Cek keberadaan model
model_status = detector.check_models_exist()
logger.info(f"Face Model  : {'Ditemukan' if model_status['face_model'] else 'TIDAK DITEMUKAN'}")
logger.info(f"Plate Model : {'Ditemukan' if model_status['plate_model'] else 'TIDAK DITEMUKAN'}")

# Muat model
if model_status['face_model'] or model_status['plate_model']:
    logger.info("Memuat model YOLOv8...")
    success = detector.load_models()
    if success:
        model_info = detector.get_model_info()
        logger.log_model_load('Face', True, model_info['face_model']['class_count'])
        logger.log_model_load('Plate', True, model_info['plate_model']['class_count'])
        logger.info("Pemanasan model (Warm-up) selesai.")
    else:
        for err in detector.get_errors():
            logger.error(err)
else:
    logger.warning("Kedua model tidak ditemukan di folder models/")

# Inisialisasi database
db.init_db()
db_info = db.get_database_info()
logger.info(f"Database : {db_info['path']} ({db_info['user_count']} users)")

# ══════════════════════════════════════════════════════════
# INISIALISASI BLUEPRINTS
# ══════════════════════════════════════════════════════════

# Berikan referensi komponen ke setiap blueprint
init_dashboard(detector, db, logger)
init_verification(detector, db, verifier, logger,
                  config.UPLOADS_DIR, config.ALLOWED_EXTENSIONS)
init_history(db, logger)
init_users(db)

# Register blueprint
app.register_blueprint(dashboard_bp)
app.register_blueprint(verification_bp)
app.register_blueprint(history_bp)
app.register_blueprint(users_bp)

# ══════════════════════════════════════════════════════════
# AUTH DECORATOR
# ══════════════════════════════════════════════════════════

def login_required(f):
    """
    Decorator untuk memastikan user sudah login.
    Redirect ke halaman login jika belum.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Silakan login terlebih dahulu.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ══════════════════════════════════════════════════════════
# ROUTES - HALAMAN PUBLIK
# ══════════════════════════════════════════════════════════

@app.route('/')
def landing():
    """Redirect ke halaman login."""
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Halaman Login Administrator.

    GET: Tampilkan form login.
    POST: Proses autentikasi.
    """
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        if (username == config.ADMIN_USERNAME and
                password == config.ADMIN_PASSWORD):
            session['logged_in'] = True
            session['username'] = username
            logger.info(f"Login berhasil: {username}")
            return redirect(url_for('dashboard.dashboard'))
        else:
            logger.warning(f"Login gagal: {username}")
            flash('Username atau password salah.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Logout dan redirect ke halaman login."""
    username = session.get('username', 'unknown')
    session.clear()
    logger.info(f"Logout: {username}")
    flash('Anda telah berhasil logout.', 'success')
    return redirect(url_for('login'))


# ══════════════════════════════════════════════════════════
# SERVE UPLOADED FILES
# ══════════════════════════════════════════════════════════

@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    """Serve file dari direktori uploads."""
    return send_from_directory(config.UPLOADS_DIR, filename)


# ══════════════════════════════════════════════════════════
# PROTECT BLUEPRINT ROUTES
# ══════════════════════════════════════════════════════════

@app.before_request
def check_login():
    """
    Middleware: Cek login untuk semua route protected.
    Route publik: landing, login, static files.
    """
    # Daftar endpoint yang tidak perlu login
    public_endpoints = ['landing', 'login', 'static', None]

    if request.endpoint in public_endpoints:
        return

    # Static files tidak perlu login
    if request.path.startswith('/static/'):
        return

    # Cek login untuk endpoint lainnya
    if 'logged_in' not in session:
        return redirect(url_for('login'))


# ══════════════════════════════════════════════════════════
# ERROR HANDLERS
# ══════════════════════════════════════════════════════════

@app.errorhandler(404)
def not_found(e):
    """Handle 404 Not Found."""
    return render_template('error.html',
        error_code=404,
        error_message='Halaman Tidak Ditemukan'
    ), 404


@app.errorhandler(413)
def request_entity_too_large(e):
    """Handle 413 file terlalu besar."""
    return render_template('error.html',
        error_code=413,
        error_message='File terlalu besar. Maksimal 16 MB.'
    ), 413


@app.errorhandler(500)
def internal_error(e):
    """Handle 500 Internal Server Error."""
    logger.error(f"Internal Server Error: {str(e)}")
    return render_template('error.html',
        error_code=500,
        error_message='Terjadi Kesalahan Server'
    ), 500


# ══════════════════════════════════════════════════════════
# CONTEXT PROCESSOR
# ══════════════════════════════════════════════════════════

@app.context_processor
def inject_globals():
    """Inject variabel global ke semua template."""
    from datetime import datetime
    return {
        'app_name': 'SPARKO-CV',
        'app_version': config.APP_VERSION,
        'now': datetime.now
    }


# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════

if __name__ == '__main__':
    logger.info(f"Server berjalan di http://{config.HOST}:{config.PORT}")
    logger.info("Tekan Ctrl+C untuk menghentikan server")
    app.run(
        debug=config.DEBUG,
        host=config.HOST,
        port=config.PORT
    )
