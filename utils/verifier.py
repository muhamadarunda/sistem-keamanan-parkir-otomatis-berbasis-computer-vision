"""
verifier.py - Verification Logic Module
==========================================
Menghubungkan hasil inferensi dari kedua model YOLOv8
dengan database mapping untuk verifikasi identitas.

Alur:
    1. Terima hasil prediksi face dan plate
    2. Query database untuk mencocokkan
    3. Tentukan status VALID atau INVALID
    4. Simpan log hasil verifikasi

Penggunaan:
    verifier = Verifier(detector, database)
    result = verifier.verify_image(image_path)
"""

import os
import time
import shutil
from datetime import datetime
import cv2
from concurrent.futures import ThreadPoolExecutor


class Verifier:
    """
    Mengkoordinasikan proses verifikasi identitas.

    Alur verifikasi:
        Upload Image → Face Inference → Plate Inference →
        Database Verification → Log Result

    Attributes:
        detector: Instance ModelDetector untuk inferensi.
        db: Instance DatabaseManager untuk akses database.
        uploads_dir (str): Direktori penyimpanan gambar upload.
    """

    def __init__(self, detector, db, uploads_dir='uploads'):
        """
        Inisialisasi Verifier.

        Args:
            detector: Instance ModelDetector.
            db: Instance DatabaseManager.
            uploads_dir (str): Path direktori uploads.
        """
        self.detector = detector
        self.db = db
        self.uploads_dir = uploads_dir
        os.makedirs(uploads_dir, exist_ok=True)

    def verify_image(self, image_path, verification_type='masuk'):
        """
        Menjalankan proses verifikasi lengkap pada gambar.

        Proses:
            1. Load image ✓
            2. Inferensi face model
            3. Inferensi plate model
            4. Verifikasi database
            5. Simpan log

        Args:
            image_path (str): Path ke file gambar yang diupload.

        Returns:
            dict: Hasil verifikasi lengkap berisi:
                - face_result: Hasil prediksi wajah
                - plate_result: Hasil prediksi plat
                - verification: Status verifikasi dan data user
                - process_steps: Status setiap langkah proses
                - total_processing_time: Total waktu (ms)
                - image_filename: Nama file gambar yang disimpan
        """
        total_start = time.time()
        process_steps = []
        saved_filename = None

        # ── Step 1: Image Loaded ──
        if os.path.exists(image_path):
            process_steps.append({
                'step': 'Image Loaded',
                'status': 'success',
                'message': 'Gambar berhasil dimuat'
            })

            # Cek apakah file sudah berada di folder uploads (Opsi 1: Pangkas Double Write)
            in_uploads_dir = os.path.dirname(os.path.abspath(image_path)) == os.path.abspath(self.uploads_dir)
            if in_uploads_dir:
                saved_filename = os.path.basename(image_path)
            else:
                # Simpan gambar ke uploads dengan timestamp jika berasal dari luar folder uploads
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                ext = os.path.splitext(image_path)[1]
                saved_filename = f"verify_{timestamp}{ext}"
                saved_path = os.path.join(self.uploads_dir, saved_filename)

                try:
                    shutil.copy2(image_path, saved_path)
                except Exception:
                    # Jika copy gagal, gunakan path asli
                    saved_filename = os.path.basename(image_path)
        else:
            process_steps.append({
                'step': 'Image Loaded',
                'status': 'error',
                'message': 'File gambar tidak ditemukan'
            })
            return self._build_error_result(
                process_steps, 'File gambar tidak ditemukan'
            )

        # ── Preloading Image & Parallel Inference ──
        # Membaca gambar ke memori sekali saja (Preloading)
        img = cv2.imread(image_path)
        if img is None:
            # Fallback jika cv2 gagal membaca, gunakan string path
            img = image_path

        # Menjalankan inferensi wajah dan plat nomor secara paralel (Multithreading)
        with ThreadPoolExecutor(max_workers=2) as executor:
            future_face = executor.submit(self.detector.predict_face, img)
            future_plate = executor.submit(self.detector.predict_plate, img)
            
            face_result = future_face.result()
            plate_result = future_plate.result()

        # ── Step 2: Face Detection ──
        if face_result['success'] and face_result['class_name']:
            process_steps.append({
                'step': 'Face Detection',
                'status': 'success',
                'message': f"Terdeteksi: {face_result['class_name']} "
                           f"({face_result['confidence']:.1%}) dalam {face_result['processing_time']:.1f} ms"
            })
        elif face_result['success'] and not face_result['class_name']:
            process_steps.append({
                'step': 'Face Detection',
                'status': 'warning',
                'message': f"Tidak ada wajah terdeteksi ({face_result['processing_time']:.1f} ms)"
            })
        else:
            process_steps.append({
                'step': 'Face Detection',
                'status': 'error',
                'message': f"Gagal: {face_result.get('error', 'Inference Failed')} ({face_result['processing_time']:.1f} ms)"
            })

        # ── Step 3: Plate Detection ──
        if plate_result['success'] and plate_result['class_name']:
            process_steps.append({
                'step': 'Plate Detection',
                'status': 'success',
                'message': f"Terdeteksi: {plate_result['class_name']} "
                           f"({plate_result['confidence']:.1%}) dalam {plate_result['processing_time']:.1f} ms"
            })
        elif plate_result['success'] and not plate_result['class_name']:
            process_steps.append({
                'step': 'Plate Detection',
                'status': 'warning',
                'message': f"Tidak ada plat terdeteksi ({plate_result['processing_time']:.1f} ms)"
            })
        else:
            process_steps.append({
                'step': 'Plate Detection',
                'status': 'error',
                'message': f"Gagal: {plate_result.get('error', 'Inference Failed')} ({plate_result['processing_time']:.1f} ms)"
            })

        # ── Step 4: Database Verification ──
        verification = self._verify_against_database(
            face_result.get('class_name'),
            plate_result.get('class_name')
        )
        process_steps.append({
            'step': 'Database Verification',
            'status': 'success' if verification['status'] == 'VALID' else 'warning',
            'message': verification['message']
        })

        # Tentukan status validitas masing-masing deteksi secara independen
        face_correct = True
        plate_correct = True

        if verification['status'] == 'INVALID':
            face_class = face_result.get('class_name')
            plate_class = plate_result.get('class_name')

            # Cari user pemilik plat nomor tersebut di database
            plate_user = self.db.find_by_plate(plate_class) if plate_class else None

            if plate_user:
                # Plat nomor terdaftar di database (BENAR)
                plate_correct = True
                # Wajah pengemudi benar jika cocok dengan pemilik terdaftar plat tersebut
                face_correct = (face_class == plate_user.get('face_class')) if face_class else False
            else:
                # Plat nomor tidak terdaftar di database (SALAH)
                plate_correct = False
                # Wajah benar jika terdaftar di database
                face_correct = (self.db.find_by_face(face_class) is not None) if face_class else False

        # ── Annotate and save the image with bounding boxes ──
        if not isinstance(img, str) and img is not None and saved_filename:
            saved_path = os.path.join(self.uploads_dir, saved_filename)
            try:
                annotated_img = self._draw_detections(img, face_result, plate_result, face_correct, plate_correct)
                cv2.imwrite(saved_path, annotated_img)
            except Exception:
                # Silently fail drawing to keep verification working
                pass

        # ── Step 5: Log Saved ──
        total_time = (time.time() - total_start) * 1000  # ms
        log_result = self.db.add_log(
            face_prediction=face_result.get('class_name'),
            face_confidence=face_result.get('confidence', 0.0),
            plate_prediction=plate_result.get('class_name'),
            plate_confidence=plate_result.get('confidence', 0.0),
            verification_result=verification['status'],
            processing_time=total_time,
            image_path=saved_filename,
            verification_type=verification_type
        )

        if log_result['success']:
            process_steps.append({
                'step': 'Log Saved',
                'status': 'success',
                'message': 'Log verifikasi tersimpan'
            })
        else:
            process_steps.append({
                'step': 'Log Saved',
                'status': 'error',
                'message': log_result['message']
            })

        verification_response = {
            **verification,
            'face_correct': face_correct,
            'plate_correct': plate_correct
        }

        return {
            'success': True,
            'face_result': face_result,
            'plate_result': plate_result,
            'verification': verification_response,
            'process_steps': process_steps,
            'total_processing_time': round(total_time, 2),
            'image_filename': saved_filename
        }

    def _draw_detections(self, img, face_result, plate_result, face_correct=True, plate_correct=True):
        """
        Menggambar bounding box dan label untuk wajah dan plat nomor.
        Jika salah satu salah (INVALID), digambar silang merah sebagai penunjuk error.
        """
        if img is None or isinstance(img, str):
            return img

        annotated_img = img.copy()
        height, width = annotated_img.shape[:2]

        # Parameter skala dinamis berdasarkan lebar gambar (ditingkatkan lagi agar lebih terbaca)
        scale_factor = max(1.2, width / 600.0)
        font_scale = 0.8 * scale_factor
        font_thickness = max(2, int(2.5 * scale_factor))
        box_thickness = max(3, int(3.0 * scale_factor))
        corner_thickness = max(4, int(6.0 * scale_factor))
        corner_length = max(20, int(30.0 * scale_factor))

        # Palette Warna (BGR)
        COLOR_FACE = (255, 120, 0)      # Biru/Cyan untuk Wajah VALID
        COLOR_PLATE = (0, 140, 255)     # Orange/Amber untuk Plat VALID
        COLOR_ERROR = (0, 0, 255)       # Merah untuk deteksi salah

        # Helper lokal untuk menggambar siku pojok
        def draw_corners(canvas, x1_c, y1_c, x2_c, y2_c, col):
            # Top-Left
            cv2.line(canvas, (x1_c, y1_c), (x1_c + corner_length, y1_c), col, corner_thickness)
            cv2.line(canvas, (x1_c, y1_c), (x1_c, y1_c + corner_length), col, corner_thickness)
            # Top-Right
            cv2.line(canvas, (x2_c, y1_c), (x2_c - corner_length, y1_c), col, corner_thickness)
            cv2.line(canvas, (x2_c, y1_c), (x2_c, y1_c + corner_length), col, corner_thickness)
            # Bottom-Left
            cv2.line(canvas, (x1_c, y2_c), (x1_c + corner_length, y2_c), col, corner_thickness)
            cv2.line(canvas, (x1_c, y2_c), (x1_c, y2_c - corner_length), col, corner_thickness)
            # Bottom-Right
            cv2.line(canvas, (x2_c, y2_c), (x2_c - corner_length, y2_c), col, corner_thickness)
            cv2.line(canvas, (x2_c, y2_c), (x2_c, y2_c - corner_length), col, corner_thickness)

        # Menggambar deteksi wajah
        if face_result.get('success') and face_result.get('bbox'):
            bbox = face_result['bbox']
            class_name = face_result.get('class_name') or 'Wajah'
            confidence = face_result.get('confidence', 0.0)
            x1, y1, x2, y2 = map(int, bbox)

            if face_correct:
                # Gambar box valid (Biru)
                cv2.rectangle(annotated_img, (x1, y1), (x2, y2), COLOR_FACE, box_thickness)
                draw_corners(annotated_img, x1, y1, x2, y2, COLOR_FACE)

                # Label teks
                label = f"Wajah: {class_name} ({confidence:.1%})"
                (w, h), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
                label_y = y1 - 8 if y1 - 8 > h + 12 else y1 + h + 12
                label_x = x1

                cv2.rectangle(annotated_img, (label_x, label_y - h - 6), (label_x + w + 10, label_y + baseline + 4), COLOR_FACE, -1)
                cv2.putText(annotated_img, label, (label_x + 5, label_y), cv2.FONT_HERSHEY_SIMPLEX,
                            font_scale, (255, 255, 255), font_thickness, cv2.LINE_AA)
            else:
                # Gambar box salah (Merah)
                cv2.rectangle(annotated_img, (x1, y1), (x2, y2), COLOR_ERROR, box_thickness)
                draw_corners(annotated_img, x1, y1, x2, y2, COLOR_ERROR)
                # Tanda silang merah memenuhi kotak
                line_w = max(3, int(4.0 * scale_factor))
                cv2.line(annotated_img, (x1, y1), (x2, y2), COLOR_ERROR, line_w, cv2.LINE_AA)
                cv2.line(annotated_img, (x1, y2), (x2, y1), COLOR_ERROR, line_w, cv2.LINE_AA)

        # Menggambar deteksi plat nomor
        if plate_result.get('success') and plate_result.get('bbox'):
            bbox = plate_result['bbox']
            class_name = plate_result.get('class_name') or 'Plat'
            confidence = plate_result.get('confidence', 0.0)
            x1, y1, x2, y2 = map(int, bbox)

            if plate_correct:
                # Gambar box valid (Orange)
                cv2.rectangle(annotated_img, (x1, y1), (x2, y2), COLOR_PLATE, box_thickness)
                draw_corners(annotated_img, x1, y1, x2, y2, COLOR_PLATE)

                # Label teks
                label = f"Plat: {class_name} ({confidence:.1%})"
                (w, h), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
                label_y = y1 - 8 if y1 - 8 > h + 12 else y1 + h + 12
                label_x = x1

                cv2.rectangle(annotated_img, (label_x, label_y - h - 6), (label_x + w + 10, label_y + baseline + 4), COLOR_PLATE, -1)
                cv2.putText(annotated_img, label, (label_x + 5, label_y), cv2.FONT_HERSHEY_SIMPLEX,
                            font_scale, (255, 255, 255), font_thickness, cv2.LINE_AA)
            else:
                # Gambar box salah (Merah)
                cv2.rectangle(annotated_img, (x1, y1), (x2, y2), COLOR_ERROR, box_thickness)
                draw_corners(annotated_img, x1, y1, x2, y2, COLOR_ERROR)
                # Tanda silang merah memenuhi kotak
                line_w = max(3, int(4.0 * scale_factor))
                cv2.line(annotated_img, (x1, y1), (x2, y2), COLOR_ERROR, line_w, cv2.LINE_AA)
                cv2.line(annotated_img, (x1, y2), (x2, y1), COLOR_ERROR, line_w, cv2.LINE_AA)

        return annotated_img

    def _verify_against_database(self, face_class, plate_class):
        """
        Memverifikasi hasil prediksi terhadap database.

        Args:
            face_class (str): Nama class wajah terdeteksi.
            plate_class (str): Nama class plat terdeteksi.

        Returns:
            dict: Hasil verifikasi dengan status dan data user.
        """
        # Jika salah satu tidak terdeteksi
        if not face_class and not plate_class:
            return {
                'status': 'INVALID',
                'message': 'Wajah dan plat tidak terdeteksi',
                'user': None,
                'detail': 'no_detection'
            }

        if not face_class:
            return {
                'status': 'INVALID',
                'message': 'Wajah tidak terdeteksi',
                'user': None,
                'detail': 'no_face'
            }

        if not plate_class:
            return {
                'status': 'INVALID',
                'message': 'Plat tidak terdeteksi',
                'user': None,
                'detail': 'no_plate'
            }

        # Query database: SELECT * FROM users
        # WHERE face_class = ? AND plate_class = ?
        user = self.db.verify_user(face_class, plate_class)

        if user:
            return {
                'status': 'VALID',
                'message': f"User terverifikasi: {user['nama']} ({user['user_id']})",
                'user': user,
                'detail': 'matched'
            }
        else:
            # Cek apakah face atau plate terdaftar secara terpisah
            face_user = self.db.find_by_face(face_class)
            plate_user = self.db.find_by_plate(plate_class)

            if face_user and plate_user:
                return {
                    'status': 'INVALID',
                    'message': f"Wajah milik {face_user['nama']}, "
                              f"plat milik {plate_user['nama']}. "
                              f"Kombinasi tidak cocok.",
                    'user': None,
                    'detail': 'mismatch'
                }
            elif face_user:
                return {
                    'status': 'INVALID',
                    'message': f"Wajah dikenali ({face_user['nama']}), "
                              f"tetapi plat '{plate_class}' tidak sesuai.",
                    'user': None,
                    'detail': 'plate_mismatch'
                }
            elif plate_user:
                return {
                    'status': 'INVALID',
                    'message': f"Plat dikenali ({plate_user['nama']}), "
                              f"tetapi wajah '{face_class}' tidak sesuai.",
                    'user': None,
                    'detail': 'face_mismatch'
                }
            else:
                return {
                    'status': 'INVALID',
                    'message': 'Wajah dan plat tidak terdaftar dalam database',
                    'user': None,
                    'detail': 'not_registered'
                }

    def _build_error_result(self, process_steps, error_message):
        """
        Membangun hasil error standar.

        Args:
            process_steps (list): Langkah-langkah yang sudah dilalui.
            error_message (str): Pesan error.

        Returns:
            dict: Hasil verifikasi dengan status error.
        """
        return {
            'success': False,
            'face_result': {
                'success': False, 'class_name': None,
                'confidence': 0.0, 'bbox': None,
                'processing_time': 0.0, 'error': error_message
            },
            'plate_result': {
                'success': False, 'class_name': None,
                'confidence': 0.0, 'bbox': None,
                'processing_time': 0.0, 'error': error_message
            },
            'verification': {
                'status': 'INVALID',
                'message': error_message,
                'user': None,
                'detail': 'error'
            },
            'process_steps': process_steps,
            'total_processing_time': 0.0,
            'image_filename': None
        }
