"""
history.py - History Route
============================
Blueprint untuk halaman riwayat log verifikasi.
Mendukung DataTable, search, pagination, filter, dan export CSV.
"""

import csv
import io
from flask import (
    Blueprint, render_template, jsonify,
    make_response, request
)

history_bp = Blueprint('history', __name__)

# Referensi ke komponen global
_db = None
_logger = None


def init_history(db, logger):
    """
    Inisialisasi referensi komponen untuk blueprint.

    Args:
        db: Instance DatabaseManager.
        logger: Instance SystemLogger.
    """
    global _db, _logger
    _db = db
    _logger = logger


@history_bp.route('/history')
def history():
    """
    Halaman History.

    DataTable modern dengan kolom:
        Tanggal, Foto, Face, Plate,
        Confidence Face, Confidence Plate,
        Processing Time, Status
    """
    return render_template('history.html',
        active_page='history'
    )


@history_bp.route('/api/logs')
def api_get_logs():
    """
    API: Mengambil semua log untuk DataTable.

    Response:
        JSON berisi array log.
    """
    logs = _db.get_all_logs()
    return jsonify({
        'success': True,
        'logs': logs,
        'count': len(logs)
    })


@history_bp.route('/api/logs/export')
def api_export_csv():
    """
    API: Export log ke format CSV.

    Response:
        File CSV dengan header:
            Tanggal, Face, Plate, Confidence Face,
            Confidence Plate, Processing Time, Status
    """
    logs = _db.get_all_logs()

    # Buat CSV di memory
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        'Tanggal', 'Face Prediction', 'Plate Prediction',
        'Confidence Face', 'Confidence Plate',
        'Processing Time (ms)', 'Status'
    ])

    # Data
    for log in logs:
        writer.writerow([
            log.get('timestamp', '-'),
            log.get('face_prediction', '-'),
            log.get('plate_prediction', '-'),
            f"{log.get('face_confidence', 0):.4f}",
            f"{log.get('plate_confidence', 0):.4f}",
            f"{log.get('processing_time', 0):.2f}",
            log.get('verification_result', '-')
        ])

    # Response sebagai file CSV
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = (
        'attachment; filename=verification_logs.csv'
    )

    _logger.info("Log diekspor ke CSV")
    return response


@history_bp.route('/api/logs/clear', methods=['POST'])
def api_clear_logs():
    """
    API: Menghapus log berdasarkan kriteria/mode tertentu.

    Request JSON:
        {
            "mode": "all" | "selected" | "1_day" | "1_week" | "1_month",
            "ids": [1, 2, 3] (opsional, untuk mode 'selected')
        }

    Response:
        JSON berisi status operasi.
    """
    data = request.get_json() or {}
    mode = data.get('mode', 'all')
    log_ids = data.get('ids', [])

    result = _db.delete_logs(mode, log_ids)
    if result['success']:
        _logger.info(f"Log dihapus dengan mode '{mode}': {result['message']}")
    return jsonify(result)
