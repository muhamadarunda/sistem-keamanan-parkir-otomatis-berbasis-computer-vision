"""
detector.py - Model Detection & Inference Module
==================================================
Menangani pemuatan model YOLOv8 dan inferensi
untuk Face Recognition dan Plate Recognition.

Model class names dibaca otomatis dari model.names.
Tidak ada class yang ditulis secara manual.

Penggunaan:
    detector = ModelDetector()
    detector.load_models()
    result = detector.predict_face(image_path)
    result = detector.predict_plate(image_path)
"""

import os
import time
from pathlib import Path


class ModelDetector:
    """
    Mengelola pemuatan dan inferensi model YOLOv8.

    Attributes:
        face_model: Instance YOLO untuk face recognition.
        plate_model: Instance YOLO untuk plate recognition.
        face_classes (list): Daftar class wajah dari model.
        plate_classes (list): Daftar class plat dari model.
        errors (list): Pesan error saat pemuatan model.
    """

    def __init__(self, face_model_path, plate_model_path,
                 confidence_threshold=0.25, img_size=640):
        """
        Inisialisasi ModelDetector.

        Args:
            face_model_path (str): Path ke file face model (.pt).
            plate_model_path (str): Path ke file plate model (.pt).
            confidence_threshold (float): Minimum confidence untuk deteksi.
            img_size (int): Ukuran gambar untuk inferensi.
        """
        self.face_model_path = Path(face_model_path)
        self.plate_model_path = Path(plate_model_path)
        self.confidence_threshold = confidence_threshold
        self.img_size = img_size

        self.face_model = None
        self.plate_model = None
        self.face_classes = []
        self.plate_classes = []
        self.errors = []

    # ──────────────────────────────────────────────────────
    # MODEL LOADING
    # ──────────────────────────────────────────────────────

    def check_models_exist(self):
        """
        Mengecek keberadaan file model.

        Returns:
            dict: Status keberadaan setiap model.
        """
        return {
            'face_model': self.face_model_path.exists(),
            'plate_model': self.plate_model_path.exists()
        }

    def load_models(self):
        """
        Memuat kedua model YOLOv8 dan membaca class names.
        Class names dibaca dari model.names secara otomatis.

        Returns:
            bool: True jika setidaknya satu model berhasil dimuat.
        """
        self.errors = []

        # ── Muat Face Model ──
        if self.face_model_path.exists():
            try:
                from ultralytics import YOLO
                # Tentukan task secara eksplisit untuk menghilangkan warning
                self.face_model = YOLO(str(self.face_model_path), task='detect')
                # model.names: dict {0: 'class0', 1: 'class1', ...}
                self.face_classes = list(self.face_model.names.values())
            except Exception as e:
                self.errors.append(f"Face Model Error: {str(e)}")
                self.face_classes = []
        else:
            self.errors.append(
                f"Face Model Not Found: {self.face_model_path.name} "
                f"tidak ditemukan di folder models/"
            )

        # ── Muat Plate Model ──
        if self.plate_model_path.exists():
            try:
                from ultralytics import YOLO
                # Tentukan task secara eksplisit untuk menghilangkan warning
                self.plate_model = YOLO(str(self.plate_model_path), task='detect')
                self.plate_classes = list(self.plate_model.names.values())
            except Exception as e:
                self.errors.append(f"Plate Model Error: {str(e)}")
                self.plate_classes = []
        else:
            self.errors.append(
                f"Plate Model Not Found: {self.plate_model_path.name} "
                f"tidak ditemukan di folder models/"
            )

        # ── Warm-up Model ──
        if self.face_model is not None or self.plate_model is not None:
            self.warmup()

        return len(self.errors) == 0

    def warmup(self):
        """
        Menjalankan dummy inference untuk memanaskan (warm-up) kedua model YOLOv8 saat startup.
        Mengalokasikan memori tensor, menginisialisasi C++ execution kernels, dan memasukkan
        instruksi ke CPU cache agar verifikasi pertama pengguna tidak mengalami 'cold start delay'.
        """
        import numpy as np
        from concurrent.futures import ThreadPoolExecutor

        dummy_img = np.zeros((self.img_size, self.img_size, 3), dtype=np.uint8)

        def _dummy_predict_face():
            if self.face_model is not None:
                try:
                    self.face_model(dummy_img, conf=self.confidence_threshold, imgsz=self.img_size, verbose=False)
                except Exception:
                    pass

        def _dummy_predict_plate():
            if self.plate_model is not None:
                try:
                    self.plate_model(dummy_img, conf=self.confidence_threshold, imgsz=self.img_size, verbose=False)
                except Exception:
                    pass

        with ThreadPoolExecutor(max_workers=2) as executor:
            f1 = executor.submit(_dummy_predict_face)
            f2 = executor.submit(_dummy_predict_plate)
            f1.result()
            f2.result()

    # ──────────────────────────────────────────────────────
    # INFERENSI
    # ──────────────────────────────────────────────────────

    def predict_face(self, image):
        """
        Menjalankan inferensi face recognition pada gambar.

        Args:
            image (str/numpy.ndarray): Path ke file gambar atau numpy array gambar.

        Returns:
            dict: Hasil prediksi berisi:
                - success (bool)
                - class_name (str): Nama class terdeteksi
                - confidence (float): Confidence score (0-1)
                - bbox (list): Bounding box [x1, y1, x2, y2]
                - processing_time (float): Waktu inferensi (ms)
                - error (str): Pesan error jika gagal
        """
        if self.face_model is None:
            return {
                'success': False,
                'class_name': None,
                'confidence': 0.0,
                'bbox': None,
                'processing_time': 0.0,
                'error': 'Face Model Not Found'
            }

        try:
            start_time = time.time()
            results = self.face_model(
                image,
                conf=self.confidence_threshold,
                imgsz=self.img_size,
                verbose=False
            )
            elapsed = (time.time() - start_time) * 1000  # ms

            # Ambil prediksi dengan confidence tertinggi
            if len(results) > 0 and len(results[0].boxes) > 0:
                boxes = results[0].boxes
                # Cari index dengan confidence tertinggi
                best_idx = boxes.conf.argmax().item()
                class_id = int(boxes.cls[best_idx].item())
                confidence = float(boxes.conf[best_idx].item())
                bbox = boxes.xyxy[best_idx].tolist()
                class_name = self.face_model.names[class_id]

                return {
                    'success': True,
                    'class_name': class_name,
                    'confidence': confidence,
                    'bbox': bbox,
                    'processing_time': round(elapsed, 2),
                    'error': None
                }
            else:
                return {
                    'success': True,
                    'class_name': None,
                    'confidence': 0.0,
                    'bbox': None,
                    'processing_time': round(elapsed, 2),
                    'error': 'No face detected'
                }

        except Exception as e:
            return {
                'success': False,
                'class_name': None,
                'confidence': 0.0,
                'bbox': None,
                'processing_time': 0.0,
                'error': f'Inference Failed: {str(e)}'
            }

    def predict_plate(self, image):
        """
        Menjalankan inferensi plate recognition pada gambar.

        Args:
            image (str/numpy.ndarray): Path ke file gambar atau numpy array gambar.

        Returns:
            dict: Hasil prediksi (format sama dengan predict_face).
        """
        if self.plate_model is None:
            return {
                'success': False,
                'class_name': None,
                'confidence': 0.0,
                'bbox': None,
                'processing_time': 0.0,
                'error': 'Plate Model Not Found'
            }

        try:
            start_time = time.time()
            results = self.plate_model(
                image,
                conf=self.confidence_threshold,
                imgsz=self.img_size,
                verbose=False
            )
            elapsed = (time.time() - start_time) * 1000  # ms

            if len(results) > 0 and len(results[0].boxes) > 0:
                boxes = results[0].boxes
                best_idx = boxes.conf.argmax().item()
                class_id = int(boxes.cls[best_idx].item())
                confidence = float(boxes.conf[best_idx].item())
                bbox = boxes.xyxy[best_idx].tolist()
                class_name = self.plate_model.names[class_id]

                return {
                    'success': True,
                    'class_name': class_name,
                    'confidence': confidence,
                    'bbox': bbox,
                    'processing_time': round(elapsed, 2),
                    'error': None
                }
            else:
                return {
                    'success': True,
                    'class_name': None,
                    'confidence': 0.0,
                    'bbox': None,
                    'processing_time': round(elapsed, 2),
                    'error': 'No plate detected'
                }

        except Exception as e:
            return {
                'success': False,
                'class_name': None,
                'confidence': 0.0,
                'bbox': None,
                'processing_time': 0.0,
                'error': f'Inference Failed: {str(e)}'
            }

    # ──────────────────────────────────────────────────────
    # GETTER METHODS
    # ──────────────────────────────────────────────────────

    def get_face_classes(self):
        """Daftar class wajah yang telah diurutkan."""
        return sorted(self.face_classes)

    def get_plate_classes(self):
        """Daftar class plat yang telah diurutkan."""
        return sorted(self.plate_classes)

    def get_errors(self):
        """Daftar error yang terjadi saat pemuatan model."""
        return self.errors

    def get_model_info(self):
        """
        Informasi lengkap tentang model yang dimuat.

        Returns:
            dict: Status, path, jumlah class untuk setiap model.
        """
        return {
            'face_model': {
                'loaded': self.face_model is not None,
                'filename': self.face_model_path.name,
                'path': str(self.face_model_path),
                'exists': self.face_model_path.exists(),
                'type': 'OpenVINO' if self.face_model_path.is_dir() else 'PyTorch (.pt)',
                'class_count': len(self.face_classes),
                'classes': self.get_face_classes()
            },
            'plate_model': {
                'loaded': self.plate_model is not None,
                'filename': self.plate_model_path.name,
                'path': str(self.plate_model_path),
                'exists': self.plate_model_path.exists(),
                'type': 'OpenVINO' if self.plate_model_path.is_dir() else 'PyTorch (.pt)',
                'class_count': len(self.plate_classes),
                'classes': self.get_plate_classes()
            }
        }
