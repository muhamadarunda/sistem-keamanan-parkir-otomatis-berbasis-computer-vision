"""
verification.py - Verification Route
=======================================
Blueprint untuk halaman verifikasi utama.
Menangani upload gambar dan proses verifikasi.
"""

import os
import uuid
from flask import (
    Blueprint, render_template, request,
    jsonify, current_app
)
from werkzeug.utils import secure_filename

verification_bp = Blueprint('verification', __name__)

# Referensi ke komponen global
_detector = None
_db = None
_verifier = None
_logger = None
_uploads_dir = None
_allowed_extensions = None


def init_verification(detector, db, verifier, logger,
                      uploads_dir, allowed_extensions):
    """
    Inisialisasi referensi komponen untuk blueprint.

    Args:
        detector: Instance ModelDetector.
        db: Instance DatabaseManager.
        verifier: Instance Verifier.
        logger: Instance SystemLogger.
        uploads_dir (str): Path direktori uploads.
        allowed_extensions (set): Ekstensi file yang diizinkan.
    """
    global _detector, _db, _verifier, _logger
    global _uploads_dir, _allowed_extensions
    _detector = detector
    _db = db
    _verifier = verifier
    _logger = logger
    _uploads_dir = uploads_dir
    _allowed_extensions = allowed_extensions


def _allowed_file(filename):
    """
    Cek apakah ekstensi file diizinkan.

    Args:
        filename (str): Nama file.

    Returns:
        bool: True jika ekstensi diizinkan.
    """
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower() in _allowed_extensions)


@verification_bp.route('/verification')
def verification():
    """
    Halaman Verification.
    Menerima parameter query 'type' untuk membedakan antara Masuk dan Keluar.
    """
    v_type = request.args.get('type', 'masuk')
    if v_type not in ['masuk', 'keluar']:
        v_type = 'masuk'
        
    # Get today's stats to display on the live metrics card
    today_stats = _db.get_today_stats() if _db else {}
    
    return render_template('verification.html',
        active_page=f'verification_{v_type}',
        verification_type=v_type,
        masuk_hari_ini=today_stats.get('masuk', 0),
        keluar_hari_ini=today_stats.get('keluar', 0),
        berhasil_hari_ini=today_stats.get('berhasil', 0),
        ditolak_hari_ini=today_stats.get('ditolak', 0)
    )


@verification_bp.route('/api/verify', methods=['POST'])
def api_verify():
    """
    API: Menjalankan proses verifikasi pada gambar yang diupload.

    Request:
        multipart/form-data dengan field 'image'

    Response:
        JSON berisi hasil verifikasi lengkap.
    """
    # Validasi file
    if 'image' not in request.files:
        return jsonify({
            'success': False,
            'error': 'Tidak ada file gambar yang diupload'
        }), 400

    file = request.files['image']

    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'Tidak ada file yang dipilih'
        }), 400

    if not _allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': 'Format file tidak didukung. '
                    'Gunakan: PNG, JPG, JPEG, BMP, WEBP'
        }), 400

    try:
        # Generate nama file final ber-timestamp dengan random suffix untuk mencegah collision (Opsi 1)
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        random_suffix = uuid.uuid4().hex[:6]
        filename = secure_filename(file.filename)
        ext = os.path.splitext(filename)[1]
        final_filename = f"verify_{timestamp}_{random_suffix}{ext}"
        final_path = os.path.join(_uploads_dir, final_filename)
        
        # Simpan file langsung ke tujuan akhir (Hanya 1x tulis)
        file.save(final_path)

        # Ambil jenis verifikasi dari request (default: masuk) (Opsi 1 & 2)
        verification_type = request.form.get('type', 'masuk')
        if verification_type not in ['masuk', 'keluar']:
            verification_type = 'masuk'

        # Jalankan verifikasi
        result = _verifier.verify_image(final_path, verification_type=verification_type)

        # Log ke sistem
        if result['success']:
            _logger.log_verification(
                face_class=result['face_result'].get('class_name'),
                plate_class=result['plate_result'].get('class_name'),
                status=result['verification']['status'],
                time_ms=result['total_processing_time']
            )

        # Hapus file temp tidak diperlukan karena sudah disimpan sekali langsung di tujuan akhir
        # (Kondisi tetap aman dan tidak akan menghapus file final)

        return jsonify(result)

    except Exception as e:
        _logger.error(f"Verification error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Inference Failed: {str(e)}'
        }), 500
