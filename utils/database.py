"""
database.py - Database Management Module
==========================================
Menangani semua operasi SQLite untuk tabel users dan logs.
Tabel users menggunakan skema dari Database Mapping Generator.
Tabel logs menyimpan catatan setiap proses verifikasi.

Penggunaan:
    db = DatabaseManager(db_path='database/users.db')
    db.init_db()
    user = db.verify_user('Arunda', 'AE3001VE')
"""

import sqlite3
import os
from datetime import datetime
from pathlib import Path


class DatabaseManager:
    """
    Mengelola operasi database SQLite untuk users dan logs.

    Tabel 'users' (dari Mapping Generator):
        id, user_id, nama, face_class, plate_class, created_at

    Tabel 'logs' (baru):
        id, timestamp, face_prediction, face_confidence,
        plate_prediction, plate_confidence, verification_result,
        processing_time, image_path
    """

    def __init__(self, db_path='database/users.db'):
        """
        Inisialisasi DatabaseManager.

        Args:
            db_path (str): Path ke file database SQLite.
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self):
        """
        Membuat koneksi database dengan Row factory.

        Returns:
            sqlite3.Connection: Koneksi database.
        """
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def database_exists(self):
        """Cek apakah file database ada."""
        return self.db_path.exists()

    # ──────────────────────────────────────────────────────
    # INISIALISASI
    # ──────────────────────────────────────────────────────

    def init_db(self):
        """
        Inisialisasi database.
        - Tabel 'users' TIDAK dibuat ulang (sudah ada dari Mapping Generator)
        - Tabel 'logs' dibuat jika belum ada
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        # Buat tabel logs jika belum ada
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                face_prediction TEXT,
                face_confidence REAL DEFAULT 0.0,
                plate_prediction TEXT,
                plate_confidence REAL DEFAULT 0.0,
                verification_result TEXT DEFAULT 'INVALID',
                processing_time REAL DEFAULT 0.0,
                image_path TEXT,
                verification_type TEXT DEFAULT 'masuk'
            )
        ''')

        # Migrasi: Tambahkan kolom verification_type jika tabel logs sudah ada sebelumnya
        try:
            cursor.execute("SELECT verification_type FROM logs LIMIT 1")
        except sqlite3.OperationalError:
            try:
                cursor.execute("ALTER TABLE logs ADD COLUMN verification_type TEXT DEFAULT 'masuk'")
            except Exception:
                pass

        conn.commit()
        conn.close()

    # ──────────────────────────────────────────────────────
    # USER OPERATIONS
    # ──────────────────────────────────────────────────────

    def get_all_users(self):
        """
        Mengambil semua data user dari database.

        Returns:
            list[dict]: Daftar user.
        """
        if not self.database_exists():
            return []

        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users ORDER BY id ASC')
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception:
            return []

    def get_user_count(self):
        """
        Menghitung jumlah user di database.

        Returns:
            int: Jumlah user.
        """
        if not self.database_exists():
            return 0

        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) as count FROM users')
            count = cursor.fetchone()['count']
            conn.close()
            return count
        except Exception:
            return 0

    def verify_user(self, face_class, plate_class):
        """
        Memverifikasi user berdasarkan face_class dan plate_class.

        Query:
            SELECT * FROM users
            WHERE face_class = ? AND plate_class = ?

        Args:
            face_class (str): Nama class wajah hasil prediksi.
            plate_class (str): Nama class plat hasil prediksi.

        Returns:
            dict or None: Data user jika ditemukan, None jika tidak.
        """
        if not self.database_exists():
            return None

        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM users WHERE face_class = ? AND plate_class = ?',
                (face_class, plate_class)
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                return dict(row)
            return None
        except Exception:
            return None

    def find_by_face(self, face_class):
        """
        Mencari user berdasarkan face_class saja.

        Args:
            face_class (str): Nama class wajah.

        Returns:
            dict or None: Data user jika ditemukan.
        """
        if not self.database_exists():
            return None

        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM users WHERE face_class = ?',
                (face_class,)
            )
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception:
            return None

    def find_by_plate(self, plate_class):
        """
        Mencari user berdasarkan plate_class saja.

        Args:
            plate_class (str): Nama class plat.

        Returns:
            dict or None: Data user jika ditemukan.
        """
        if not self.database_exists():
            return None

        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM users WHERE plate_class = ?',
                (plate_class,)
            )
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception:
            return None

    # ──────────────────────────────────────────────────────
    # LOG OPERATIONS
    # ──────────────────────────────────────────────────────

    def add_log(self, face_prediction, face_confidence,
                plate_prediction, plate_confidence,
                verification_result, processing_time, image_path,
                verification_type='masuk'):
        """
        Menambahkan log baru ke database.

        Args:
            face_prediction (str): Nama wajah terdeteksi.
            face_confidence (float): Confidence score wajah.
            plate_prediction (str): Plat nomor terdeteksi.
            plate_confidence (float): Confidence score plat.
            verification_result (str): Status verifikasi (VALID/INVALID).
            processing_time (float): Waktu proses (ms).
            image_path (str): Nama file gambar log.
            verification_type (str): Jenis verifikasi ('masuk' atau 'keluar').

        Returns:
            dict: Hasil operasi.
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO logs (
                    timestamp, face_prediction, face_confidence,
                    plate_prediction, plate_confidence,
                    verification_result, processing_time, image_path,
                    verification_type
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                face_prediction or '-',
                round(face_confidence, 4),
                plate_prediction or '-',
                round(plate_confidence, 4),
                verification_result,
                round(processing_time, 2),
                image_path,
                verification_type
            ))
            conn.commit()
            conn.close()
            return {'success': True, 'message': 'Log berhasil disimpan'}
        except Exception as e:
            return {'success': False, 'message': f'Database Query Failed: {str(e)}'}

    def get_all_logs(self):
        """
        Mengambil semua log dari database, terbaru di atas.

        Returns:
            list[dict]: Daftar log.
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM logs ORDER BY id DESC')
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception:
            return []
    def get_today_stats(self):
        """
        Mengambil statistik aktivitas verifikasi hari ini.

        Returns:
            dict: Statistik hari ini.
        """
        stats = {
            'masuk': 0,
            'keluar': 0,
            'berhasil': 0,
            'ditolak': 0
        }
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Count masuk
            cursor.execute("SELECT COUNT(*) FROM logs WHERE verification_type = 'masuk' AND date(timestamp) = date('now', 'localtime')")
            stats['masuk'] = cursor.fetchone()[0]
            
            # Count keluar
            cursor.execute("SELECT COUNT(*) FROM logs WHERE verification_type = 'keluar' AND date(timestamp) = date('now', 'localtime')")
            stats['keluar'] = cursor.fetchone()[0]
            
            # Count berhasil
            cursor.execute("SELECT COUNT(*) FROM logs WHERE verification_result = 'VALID' AND date(timestamp) = date('now', 'localtime')")
            stats['berhasil'] = cursor.fetchone()[0]
            
            # Count ditolak
            cursor.execute("SELECT COUNT(*) FROM logs WHERE verification_result = 'INVALID' AND date(timestamp) = date('now', 'localtime')")
            stats['ditolak'] = cursor.fetchone()[0]
            
            conn.close()
        except Exception:
            pass
        return stats

    def get_log_count(self):
        """
        Menghitung jumlah log di database.

        Returns:
            int: Jumlah log.
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) as count FROM logs')
            count = cursor.fetchone()['count']
            conn.close()
            return count
        except Exception:
            return 0

    def clear_logs(self):
        """
        Menghapus semua log dari database.

        Returns:
            dict: Hasil operasi.
        """
        return self.delete_logs('all')

    def delete_logs(self, mode, log_ids=None):
        """
        Menghapus log berdasarkan mode:
        - 'all': Semua log
        - 'selected': Log terpilih berdasarkan log_ids
        - '1_day': Log lebih dari 1 hari
        - '1_week': Log lebih dari 1 minggu
        - '1_month': Log lebih dari 1 bulan

        Args:
            mode (str): Mode penghapusan.
            log_ids (list): List ID log (untuk mode 'selected').

        Returns:
            dict: Hasil operasi.
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            if mode == 'all':
                cursor.execute('DELETE FROM logs')
            elif mode == 'selected' and log_ids:
                placeholders = ','.join(['?'] * len(log_ids))
                cursor.execute(f'DELETE FROM logs WHERE id IN ({placeholders})', tuple(log_ids))
            elif mode == '1_day':
                cursor.execute("DELETE FROM logs WHERE timestamp < datetime('now', '-1 day', 'localtime')")
            elif mode == '1_week':
                cursor.execute("DELETE FROM logs WHERE timestamp < datetime('now', '-7 day', 'localtime')")
            elif mode == '1_month':
                cursor.execute("DELETE FROM logs WHERE timestamp < datetime('now', '-30 day', 'localtime')")
            else:
                conn.close()
                return {'success': False, 'message': 'Mode penghapusan tidak dikenal'}

            conn.commit()
            deleted = cursor.rowcount
            conn.close()
            return {
                'success': True,
                'message': f'{deleted} riwayat berhasil dihapus'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Error: {str(e)}'
            }

    # ──────────────────────────────────────────────────────
    # INFO
    # ──────────────────────────────────────────────────────

    def get_database_info(self):
        """
        Informasi lengkap tentang database.

        Returns:
            dict: Path, status, jumlah user, jumlah log.
        """
        info = {
            'path': str(self.db_path),
            'exists': self.database_exists(),
            'size': 0,
            'user_count': 0,
            'log_count': 0
        }

        if info['exists']:
            info['size'] = self.db_path.stat().st_size
            info['user_count'] = self.get_user_count()
            info['log_count'] = self.get_log_count()

        return info
