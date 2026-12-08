"""
logger.py - System Logger Module
===================================
Mencatat aktivitas sistem ke file log dan konsol.
Membantu debugging dan monitoring saat development.

Penggunaan:
    logger = SystemLogger(logs_dir='logs')
    logger.info('Server started')
    logger.error('Model not found')
"""

import os
import logging
from datetime import datetime
from pathlib import Path


class SystemLogger:
    """
    Mengelola pencatatan log sistem.

    Log disimpan ke:
        - File harian: logs/YYYY-MM-DD.log
        - Console output

    Attributes:
        logs_dir (Path): Direktori penyimpanan file log.
        logger: Instance Python logger.
    """

    def __init__(self, logs_dir='logs', name='closed-set-web'):
        """
        Inisialisasi SystemLogger.

        Args:
            logs_dir (str): Direktori untuk menyimpan file log.
            name (str): Nama logger.
        """
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        # Setup Python logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)

        # Hapus handler lama jika ada (hindari duplikat)
        if self.logger.handlers:
            self.logger.handlers.clear()

        # ── Console Handler ──
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        self.logger.addHandler(console_handler)

        # ── File Handler (harian) ──
        log_filename = datetime.now().strftime('%Y-%m-%d') + '.log'
        log_filepath = self.logs_dir / log_filename

        file_handler = logging.FileHandler(
            str(log_filepath), encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        self.logger.addHandler(file_handler)

    def info(self, message):
        """Log informasi umum."""
        self.logger.info(message)

    def warning(self, message):
        """Log peringatan."""
        self.logger.warning(message)

    def error(self, message):
        """Log error."""
        self.logger.error(message)

    def debug(self, message):
        """Log debug (hanya ke file)."""
        self.logger.debug(message)

    def log_verification(self, face_class, plate_class, status, time_ms):
        """
        Log hasil verifikasi dengan format khusus.

        Args:
            face_class (str): Class wajah terdeteksi.
            plate_class (str): Class plat terdeteksi.
            status (str): 'VALID' atau 'INVALID'.
            time_ms (float): Waktu proses (ms).
        """
        self.logger.info(
            f"VERIFICATION | Face: {face_class or '-'} | "
            f"Plate: {plate_class or '-'} | "
            f"Status: {status} | "
            f"Time: {time_ms:.1f}ms"
        )

    def log_model_load(self, model_name, success, class_count=0):
        """
        Log pemuatan model.

        Args:
            model_name (str): Nama model ('face' atau 'plate').
            success (bool): Apakah berhasil dimuat.
            class_count (int): Jumlah class dalam model.
        """
        if success:
            self.logger.info(
                f"MODEL LOADED | {model_name} | {class_count} classes"
            )
        else:
            self.logger.error(
                f"MODEL FAILED | {model_name} | Failed to load"
            )

    def log_startup(self, app_name, version, host, port):
        """
        Log startup aplikasi.

        Args:
            app_name (str): Nama aplikasi.
            version (str): Versi aplikasi.
            host (str): Host server.
            port (int): Port server.
        """
        self.logger.info("=" * 50)
        self.logger.info(f"  {app_name} v{version}")
        self.logger.info(f"  Server: http://{host}:{port}")
        self.logger.info("=" * 50)
