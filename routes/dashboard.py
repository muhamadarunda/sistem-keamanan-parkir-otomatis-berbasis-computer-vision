"""
dashboard.py - Dashboard Route
================================
Blueprint untuk halaman dashboard.
Menampilkan status sistem, model, dan statistik.
"""

from flask import Blueprint, render_template

dashboard_bp = Blueprint('dashboard', __name__)

# Referensi ke komponen global (diset oleh app.py)
_detector = None
_db = None
_logger = None


def init_dashboard(detector, db, logger):
    """
    Inisialisasi referensi komponen untuk blueprint.

    Args:
        detector: Instance ModelDetector.
        db: Instance DatabaseManager.
        logger: Instance SystemLogger.
    """
    global _detector, _db, _logger
    _detector = detector
    _db = db
    _logger = logger


@dashboard_bp.route('/dashboard')
def dashboard():
    """
    Halaman Dashboard.

    Menampilkan:
        - Jumlah user
        - Jumlah log
        - Status model (loaded/not loaded)
        - Jumlah face class
        - Jumlah plate class
        - Status database
        - Versi model
        - Status sistem
    """
    model_info = _detector.get_model_info()
    db_info = _db.get_database_info()
    today_stats = _db.get_today_stats()
    recent_logs = _db.get_all_logs()[:5] if hasattr(_db, 'get_all_logs') else []

    return render_template('dashboard.html',
        active_page='dashboard',
        model_info=model_info,
        db_info=db_info,
        total_users=_db.get_user_count(),
        masuk_hari_ini=today_stats.get('masuk', 0),
        keluar_hari_ini=today_stats.get('keluar', 0),
        berhasil_hari_ini=today_stats.get('berhasil', 0),
        ditolak_hari_ini=today_stats.get('ditolak', 0),
        recent_logs=recent_logs,
        user_count=_db.get_user_count(),
        log_count=_db.get_log_count(),
        today_stats=today_stats,
        errors=_detector.get_errors()
    )
