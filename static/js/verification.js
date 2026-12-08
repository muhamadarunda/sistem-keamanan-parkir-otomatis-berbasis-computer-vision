/**
 * SPARKO-CV — Verification Page JavaScript
 * Handles webcam toggle, file upload, verification API calls, and loading timer
 */

let currentMode = 'camera'; // 'camera' or 'upload'
let webcamStream = null;
let cameraOn = false; // Camera starts OFF
let selectedFile = null;
let isProcessing = false;
let timerInterval = null;
let timerStart = 0;

// ── DOM Elements ──
const webcamVideo = document.getElementById('webcamVideo');
const webcamError = document.getElementById('webcamError');
const cameraOffPlaceholder = document.getElementById('cameraOffPlaceholder');
const previewContainer = document.getElementById('previewContainer');
const previewImage = document.getElementById('previewImage');
const cameraStatusDot = document.getElementById('cameraStatusDot');
const cameraStatusText = document.getElementById('cameraStatusText');
const detectionOverlay = document.getElementById('detectionOverlay');
const loadingTimer = document.getElementById('loadingTimer');
const resultOverlay = document.getElementById('resultOverlay');
const captureCanvas = document.getElementById('captureCanvas');

// Buttons
const btnCapture = document.getElementById('btnCapture');
const btnToggleCam = document.getElementById('btnToggleCam');
const btnStartCam = document.getElementById('btnStartCam');
const btnVerifyUpload = document.getElementById('btnVerifyUpload');
const btnNextVerify = document.getElementById('btnNextVerify');
const btnResetUpload = document.getElementById('btnResetUpload');
const btnRetryWebcam = document.getElementById('btnRetryWebcam');
const cameraTab = document.getElementById('cameraTab');
const uploadTab = document.getElementById('uploadTab');
const fileInput = document.getElementById('fileInput');

// Result panel elements
const resultPanel = document.getElementById('resultPanel');
const resultHeader = document.getElementById('resultHeader');
const resultHeaderIcon = document.getElementById('resultHeaderIcon');
const resultHeaderText = document.getElementById('resultHeaderText');
const emptyState = document.getElementById('emptyState');
const resultSuccess = document.getElementById('resultSuccess');
const resultFailed = document.getElementById('resultFailed');
const techSection = document.getElementById('techSection');

// ── Init ──
document.addEventListener('DOMContentLoaded', function() {
    // Camera starts OFF — no initWebcam() call
    setupEventListeners();
});

function setupEventListeners() {
    btnCapture.addEventListener('click', captureAndVerify);
    btnVerifyUpload.addEventListener('click', uploadAndVerify);
    btnResetUpload.addEventListener('click', resetUploadPreview);
    btnRetryWebcam.addEventListener('click', function() { toggleCamera(true); });
    btnToggleCam.addEventListener('click', function() { toggleCamera(!cameraOn); });
    btnStartCam.addEventListener('click', function() { toggleCamera(true); });

    // File input
    fileInput.addEventListener('change', handleFileSelect);
}

// ── Camera Toggle ──
async function toggleCamera(turnOn) {
    if (turnOn) {
        await startWebcam();
    } else {
        stopWebcam();
        setCameraOff();
    }
}

async function startWebcam() {
    try {
        webcamError.classList.add('d-none');
        cameraOffPlaceholder.classList.add('d-none');
        webcamVideo.style.display = '';

        const stream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }
        });
        webcamStream = stream;
        webcamVideo.srcObject = stream;
        cameraOn = true;

        cameraStatusDot.className = 'status-dot status-dot-success';
        cameraStatusText.textContent = 'Kamera aktif';
        btnCapture.disabled = false;
        btnToggleCam.classList.add('btn-primary');
        btnToggleCam.classList.remove('btn-outline');
    } catch (err) {
        console.error('Webcam error:', err);
        webcamVideo.style.display = 'none';
        cameraOffPlaceholder.classList.add('d-none');
        webcamError.classList.remove('d-none');
        cameraOn = false;

        cameraStatusDot.className = 'status-dot status-dot-error';
        cameraStatusText.textContent = 'Kamera tidak tersedia';
        btnCapture.disabled = true;
        btnToggleCam.classList.remove('btn-primary');
        btnToggleCam.classList.add('btn-outline');
    }
}

function stopWebcam() {
    if (webcamStream) {
        webcamStream.getTracks().forEach(t => t.stop());
        webcamStream = null;
    }
    webcamVideo.srcObject = null;
    cameraOn = false;
}

function setCameraOff() {
    webcamVideo.style.display = 'none';
    webcamError.classList.add('d-none');
    cameraOffPlaceholder.classList.remove('d-none');

    cameraStatusDot.className = 'status-dot status-dot-error';
    cameraStatusText.textContent = 'Kamera mati';
    btnCapture.disabled = true;
    btnToggleCam.classList.remove('btn-primary');
    btnToggleCam.classList.add('btn-outline');
}

// ── Mode Switch ──
function switchMode(mode) {
    currentMode = mode;
    if (mode === 'camera') {
        cameraTab.classList.add('active');
        uploadTab.classList.remove('active');
        btnCapture.classList.remove('d-none');
        btnToggleCam.classList.remove('d-none');
        btnVerifyUpload.classList.add('d-none');
        uploadArea.classList.add('d-none');
        previewContainer.classList.add('d-none');

        // Restore camera state (don't auto-start)
        if (cameraOn && webcamStream) {
            webcamVideo.style.display = '';
            cameraOffPlaceholder.classList.add('d-none');
        } else {
            setCameraOff();
        }
    } else {
        uploadTab.classList.add('active');
        cameraTab.classList.remove('active');
        btnCapture.classList.add('d-none');
        btnToggleCam.classList.add('d-none');
        btnVerifyUpload.classList.remove('d-none');
        webcamVideo.style.display = 'none';
        webcamError.classList.add('d-none');
        cameraOffPlaceholder.classList.add('d-none');

        // Directly open file picker if no file selected yet
        if (!selectedFile) {
            fileInput.click();
        } else {
            previewContainer.classList.remove('d-none');
        }
    }
}

// ── File Upload ──
function handleFileSelect(e) {
    if (e.target.files.length > 0) handleFile(e.target.files[0]);
}

function handleFile(file) {
    const allowed = ['image/png', 'image/jpeg', 'image/bmp', 'image/webp'];
    if (!allowed.includes(file.type)) {
        showToast('Format file tidak didukung', 'danger');
        return;
    }
    if (file.size > 16 * 1024 * 1024) {
        showToast('Ukuran file melebihi 16MB', 'danger');
        return;
    }
    selectedFile = file;
    const reader = new FileReader();
    reader.onload = e => {
        previewImage.src = e.target.result;
        previewContainer.classList.remove('d-none');
        btnVerifyUpload.disabled = false;
    };
    reader.readAsDataURL(file);
}

function resetUploadPreview() {
    previewContainer.classList.add('d-none');
    previewImage.src = '';
    selectedFile = null;
    fileInput.value = '';
    btnVerifyUpload.disabled = true;
}

// ── Loading Timer ──
function startTimer() {
    timerStart = performance.now();
    loadingTimer.textContent = '0.000 s';
    detectionOverlay.classList.remove('d-none');

    timerInterval = setInterval(() => {
        const elapsed = (performance.now() - timerStart) / 1000;
        loadingTimer.textContent = elapsed.toFixed(3) + ' s';
    }, 16); // ~60fps update for smooth counting
}

function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
    const elapsed = (performance.now() - timerStart) / 1000;
    loadingTimer.textContent = elapsed.toFixed(3) + ' s';
    detectionOverlay.classList.add('d-none');
}

// ── Capture & Verify ──
async function captureAndVerify() {
    if (isProcessing || !webcamStream || !cameraOn) return;
    isProcessing = true;
    setProcessingState();
    startTimer();

    // Capture frame
    const ctx = captureCanvas.getContext('2d');
    captureCanvas.width = webcamVideo.videoWidth || 640;
    captureCanvas.height = webcamVideo.videoHeight || 480;
    ctx.drawImage(webcamVideo, 0, 0);

    const blob = await new Promise(r => captureCanvas.toBlob(r, 'image/jpeg', 0.9));
    const formData = new FormData();
    formData.append('image', blob, 'capture.jpg');
    formData.append('type', VERIFICATION_TYPE);

    try {
        const response = await fetch('/api/verify', { method: 'POST', body: formData });
        const data = await response.json();
        stopTimer();
        isProcessing = false;
        displayResult(data);
    } catch (err) {
        stopTimer();
        isProcessing = false;
        displayError('Gagal menghubungi server');
    }
}

async function uploadAndVerify() {
    if (isProcessing || !selectedFile) return;
    isProcessing = true;
    setProcessingState();
    startTimer();

    const formData = new FormData();
    formData.append('image', selectedFile);
    formData.append('type', VERIFICATION_TYPE);

    try {
        const response = await fetch('/api/verify', { method: 'POST', body: formData });
        const data = await response.json();
        stopTimer();
        isProcessing = false;
        displayResult(data);
    } catch (err) {
        stopTimer();
        isProcessing = false;
        displayError('Gagal menghubungi server');
    }
}

// ── Display Results ──
function setProcessingState() {
    cameraStatusDot.className = 'status-dot status-dot-warning animate-pulse';
    cameraStatusText.textContent = 'Memproses...';
    btnCapture.disabled = true;
    btnVerifyUpload.disabled = true;

    resultPanel.className = 'result-panel';
    resultHeader.className = 'result-header';
    resultHeaderText.textContent = 'MEMPROSES VERIFIKASI';
    resultHeaderIcon.setAttribute('data-lucide', 'loader-2');
    resultHeaderIcon.className = 'icon-md animate-spin';
    if (typeof lucide !== 'undefined') lucide.createIcons();

    emptyState.classList.add('d-none');
    resultSuccess.classList.add('d-none');
    resultFailed.classList.add('d-none');
    techSection.classList.add('d-none');
    btnNextVerify.classList.add('d-none');
}

function displayResult(data) {
    const verification = data.verification || {};
    const isValid = verification.status === 'VALID';
    const user = verification.user || {};
    const faceResult = data.face_result || {};
    const plateResult = data.plate_result || {};

    // Show preview image with bounding boxes
    if (data.image_filename) {
        previewImage.src = `/uploads/${data.image_filename}?t=${new Date().getTime()}`;
        previewContainer.classList.remove('d-none');
        btnResetUpload.classList.add('d-none'); // Hide reset button during result display
        if (currentMode === 'camera') {
            webcamVideo.style.display = 'none';
        }
    }

    // Result overlay tint disabled to prevent covering the annotated preview image

    resultPanel.className = `result-panel ${isValid ? 'valid' : 'invalid'}`;
    resultHeader.className = `result-header ${isValid ? 'valid' : 'invalid'}`;

    if (isValid) {
        resultHeaderText.textContent = '✅ VERIFIKASI DITERIMA';
        resultHeaderIcon.setAttribute('data-lucide', 'check-circle-2');
        resultHeaderIcon.className = 'icon-md';

        resultSuccess.classList.remove('d-none');
        document.getElementById('resNIM').textContent = user.user_id || '-';
        document.getElementById('resNama').textContent = user.nama || '-';
        document.getElementById('resPlat').textContent = plateResult.class_name || '-';
        document.getElementById('resJenis').textContent = VERIFICATION_TYPE === 'masuk' ? 'Masuk' : 'Keluar';
        document.getElementById('resWaktu').textContent = new Date().toLocaleString('id-ID', {
            day: '2-digit', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit'
        });
    } else {
        resultHeaderText.textContent = '❌ VERIFIKASI DITOLAK';
        resultHeaderIcon.setAttribute('data-lucide', 'x-circle');
        resultHeaderIcon.className = 'icon-md';

        resultFailed.classList.remove('d-none');
        document.getElementById('resAlasan').textContent = verification.message || 'Tidak terdaftar';
        
        // Cek apakah wajah & plat benar/salah
        const faceCorrect = verification.face_correct !== false;
        const plateCorrect = verification.plate_correct !== false;
        
        document.getElementById('resFailedFace').textContent = faceCorrect ? (faceResult.class_name || '-') : '-';
        document.getElementById('resFailedPlate').textContent = plateCorrect ? (plateResult.class_name || '-') : '-';
        
        document.getElementById('resFailedJenis').textContent = VERIFICATION_TYPE === 'masuk' ? 'Masuk' : 'Keluar';
        document.getElementById('resFailedWaktu').textContent = new Date().toLocaleString('id-ID', {
            day: '2-digit', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit'
        });
    }

    // Tech details — always visible
    techSection.classList.remove('d-none');
    document.getElementById('techFaceConf').textContent = faceResult.confidence ? `${(faceResult.confidence * 100).toFixed(1)}%` : '-';
    document.getElementById('techPlateConf').textContent = plateResult.confidence ? `${(plateResult.confidence * 100).toFixed(1)}%` : '-';
    document.getElementById('techProcTime').textContent = data.total_processing_time ? `${data.total_processing_time.toFixed(0)} ms` : '-';

    // Restore camera status
    if (cameraOn) {
        cameraStatusDot.className = 'status-dot status-dot-success';
        cameraStatusText.textContent = 'Kamera aktif';
        btnCapture.disabled = false;
    } else {
        cameraStatusDot.className = 'status-dot status-dot-error';
        cameraStatusText.textContent = 'Kamera mati';
    }
    btnNextVerify.classList.remove('d-none');

    if (typeof lucide !== 'undefined') lucide.createIcons();
}

function displayError(message) {
    showToast(message, 'danger');
    if (cameraOn) {
        cameraStatusDot.className = 'status-dot status-dot-success';
        cameraStatusText.textContent = 'Kamera aktif';
        btnCapture.disabled = false;
    } else {
        cameraStatusDot.className = 'status-dot status-dot-error';
        cameraStatusText.textContent = 'Kamera mati';
    }
    btnVerifyUpload.disabled = !selectedFile;
    detectionOverlay.classList.add('d-none');
}

function resetVerification() {
    resultPanel.className = 'result-panel';
    resultPanel.style.background = 'var(--card)';
    resultHeader.className = 'result-header waiting';
    resultHeaderText.textContent = 'MENUNGGU VERIFIKASI';
    resultHeaderIcon.setAttribute('data-lucide', 'loader-2');
    resultHeaderIcon.className = 'icon-md';

    emptyState.classList.remove('d-none');
    resultSuccess.classList.add('d-none');
    resultFailed.classList.add('d-none');
    techSection.classList.add('d-none');
    btnNextVerify.classList.add('d-none');

    resultOverlay.classList.add('d-none');
    resultOverlay.innerHTML = '';
    detectionOverlay.classList.add('d-none');

    // Restore reset upload button visibility
    btnResetUpload.classList.remove('d-none');

    if (currentMode === 'upload') {
        resetUploadPreview();
    } else if (currentMode === 'camera') {
        previewContainer.classList.add('d-none');
        previewImage.src = '';
        if (cameraOn) {
            webcamVideo.style.display = '';
        }
    }

    if (typeof lucide !== 'undefined') lucide.createIcons();
}
