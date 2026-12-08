"""
users.py - Users Route
========================
Blueprint untuk halaman daftar pengguna.
Menampilkan isi database users dari Mapping Generator.
"""

from flask import Blueprint, render_template, jsonify

users_bp = Blueprint('users', __name__)

# Referensi ke komponen global
_db = None


def init_users(db):
    """
    Inisialisasi referensi komponen untuk blueprint.

    Args:
        db: Instance DatabaseManager.
    """
    global _db
    _db = db


@users_bp.route('/users')
def users():
    """
    Halaman Users.

    Menampilkan DataTable dengan kolom:
        User ID, Nama, Face Class, Plate Class, Created At
    """
    all_users = _db.get_all_users()
    return render_template('users.html',
        active_page='users',
        users=all_users
    )


@users_bp.route('/api/users')
def api_get_users():
    """
    API: Mengambil semua data user.

    Response:
        JSON berisi array user.
    """
    all_users = _db.get_all_users()
    return jsonify({
        'success': True,
        'users': all_users,
        'count': len(all_users)
    })
