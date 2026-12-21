// JavaScript → Java (Spring Boot) → Python
const video = document.getElementById("video");
const previewImg = document.getElementById("previewImg");
const overlay = document.getElementById("overlay");
const overlayCtx = overlay.getContext("2d");
const placeholder = document.getElementById("placeholder");
const statusBadge = document.getElementById("statusBadge");
const metricsEl = document.getElementById("metrics");
const platesBody = document.getElementById("platesBody");

const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const switchBtn = document.getElementById("switchBtn");
const photoInput = document.getElementById("photoInput");
const refreshBtn = document.getElementById("refreshBtn");

const captureCanvas = document.createElement("canvas");
const captureCtx = captureCanvas.getContext("2d");

const MAX_CAPTURE_WIDTH = 1280;
const FRAME_PAUSE_MS = 200;

let stream = null;
let isScanning = false;
let facingMode = "environment";
let sessionId = 0;
let activeObjectUrl = null;
let lastDrawState = null;

function setStatus(text, type = "") {
    statusBadge.textContent = text;
    statusBadge.className = "status" + (type ? " " + type : "");
}

function clearOverlay() {
    const dpr = window.devicePixelRatio || 1;
    overlay.width = overlay.clientWidth * dpr;
    overlay.height = overlay.clientHeight * dpr;
    overlayCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    overlayCtx.clearRect(0, 0, overlay.clientWidth, overlay.clientHeight);
}

function getRenderedRect(el, naturalW, naturalH) {
    const viewW = el.clientWidth;
    const viewH = el.clientHeight;
    if (!naturalW || !naturalH || !viewW || !viewH) {
        return { offsetX: 0, offsetY: 0, width: viewW, height: viewH };
    }

    const mediaRatio = naturalW / naturalH;
    const viewRatio = viewW / viewH;
    let width, height, offsetX, offsetY;

    if (mediaRatio > viewRatio) {
        width = viewW;
        height = viewW / mediaRatio;
        offsetX = 0;
        offsetY = (viewH - height) / 2;
    } else {
        height = viewH;
        width = viewH * mediaRatio;
        offsetX = (viewW - width) / 2;
        offsetY = 0;
    }

    const viewerRect = overlay.getBoundingClientRect();
    const elRect = el.getBoundingClientRect();
    return {
        offsetX: offsetX + (elRect.left - viewerRect.left),
        offsetY: offsetY + (elRect.top - viewerRect.top),
        width,
        height
    };
}

function drawDetections(data, mediaEl, naturalW, naturalH) {
    clearOverlay();
    if (!data || !Array.isArray(data.detections) || !data.imageWidth || !data.imageHeight) {
        return;
    }

    const rect = getRenderedRect(mediaEl, naturalW, naturalH);
    const scaleX = rect.width / data.imageWidth;
    const scaleY = rect.height / data.imageHeight;

    overlayCtx.lineWidth = 3;
    overlayCtx.font = "bold 14px ui-monospace, SFMono-Regular, Menlo, monospace";

    for (const det of data.detections) {
        if (!Array.isArray(det.bbox) || det.bbox.length !== 4) continue;
        const [x1, y1, x2, y2] = det.bbox;
        const dx = rect.offsetX + x1 * scaleX;
        const dy = rect.offsetY + y1 * scaleY;
        const dw = (x2 - x1) * scaleX;
        const dh = (y2 - y1) * scaleY;

        const color = det.savedToDatabase ? "#22c55e" : "#38bdf8";
        overlayCtx.strokeStyle = color;
        overlayCtx.strokeRect(dx, dy, dw, dh);

        const confPct = Math.round((det.detectionConfidence ?? 0) * 100);
        const plateLabel = det.plateNumber || "PLATE";
        const suffix = det.savedToDatabase ? " [SAVED]" : "";
        const label = `${plateLabel} (${confPct}%)${suffix}`;

        const padX = 6;
        const labelH = 22;
        const labelW = overlayCtx.measureText(label).width + padX * 2;
        const labelY = dy - labelH >= 0 ? dy - labelH : dy;

        overlayCtx.fillStyle = color;
        overlayCtx.fillRect(dx, labelY, labelW, labelH);

        overlayCtx.fillStyle = "#020617";
        overlayCtx.fillText(label, dx + padX, labelY + 15);
    }

    lastDrawState = { data, mediaEl, naturalW, naturalH };
}

async function sendFrame(blob, filename, currentSessionId) {
    const formData = new FormData();
    formData.append("file", blob, filename);

    const t0 = performance.now();
    const res = await fetch("/api/plates/scan", { method: "POST", body: formData });
    const latencyMs = Math.round(performance.now() - t0);

    if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
    }

    const data = await res.json();
    if (currentSessionId !== sessionId) return null;

    const count = Array.isArray(data.detections) ? data.detections.length : 0;
    metricsEl.textContent = `Latency: ${latencyMs} ms | Plates in frame: ${count}`;

    if (data.detections && data.detections.some((d) => d.savedToDatabase)) {
        loadRecentPlates();
    }
    return data;
}

function captureVideoBlob() {
    return new Promise((resolve) => {
        const vw = video.videoWidth;
        const vh = video.videoHeight;
        if (!vw || !vh) {
            resolve(null);
            return;
        }
        const scale = vw > MAX_CAPTURE_WIDTH ? MAX_CAPTURE_WIDTH / vw : 1;
        captureCanvas.width = Math.round(vw * scale);
        captureCanvas.height = Math.round(vh * scale);
        captureCtx.drawImage(video, 0, 0, captureCanvas.width, captureCanvas.height);
        captureCanvas.toBlob((blob) => resolve(blob), "image/jpeg", 0.8);
    });
}

async function scanLoop(currentSessionId) {
    while (isScanning && currentSessionId === sessionId) {
        if (video.readyState >= 2 && video.videoWidth > 0) {
            try {
                const blob = await captureVideoBlob();
                if (blob && isScanning && currentSessionId === sessionId) {
                    const data = await sendFrame(blob, "frame.jpg", currentSessionId);
                    if (data && isScanning && currentSessionId === sessionId) {
                        drawDetections(data, video, video.videoWidth, video.videoHeight);
                    }
                }
            } catch (err) {
                if (currentSessionId === sessionId) {
                    setStatus(`Scan error: ${err.message}`, "error");
                }
            }
        }
        await new Promise((r) => setTimeout(r, FRAME_PAUSE_MS));
    }
}

function cleanupPreviewUrl() {
    if (activeObjectUrl) {
        URL.revokeObjectURL(activeObjectUrl);
        activeObjectUrl = null;
    }
}

async function startCamera() {
    //If camera is already running ,again clicking btn will lead to 2 cameras opening
    stopCamera();
    cleanupPreviewUrl();

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setStatus("Camera blocked — use HTTPS on phones or localhost", "error");
        return;
    }

    const currentSessionId = ++sessionId;
    try {
        setStatus("Starting camera...");

        // await tells JavaScript:
        // Wait for this camera request to finish before executing the next line of this function.
        stream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: { ideal: facingMode }, width: { ideal: 1280 }, height: { ideal: 720 } },
            audio: false
        });

        if (currentSessionId !== sessionId) {
            stream.getTracks().forEach((t) => t.stop());
            return;
        }
        //Show this live camera stream inside the HTML video element.
        video.srcObject = stream;
        await video.play();

        placeholder.style.display = "none";
        previewImg.style.display = "none";
        video.style.display = "block";

        isScanning = true;
        startBtn.disabled = true;
        stopBtn.disabled = false;
        switchBtn.disabled = false;

        setStatus("Scanning live...", "active");
        scanLoop(currentSessionId);
    } catch (err) {
        setStatus(`Camera error: ${err.message}`, "error");
    }
}

function stopCamera() {
    isScanning = false;
    sessionId++;
    lastDrawState = null;

    if (stream) {
        stream.getTracks().forEach((t) => t.stop());
        stream = null;
    }
    video.srcObject = null;
    video.style.display = "none";
    if (previewImg.style.display === "none") {
        placeholder.style.display = "block";
    }
    clearOverlay();

    startBtn.disabled = false;
    stopBtn.disabled = true;
    switchBtn.disabled = true;
    setStatus("Idle");
}

async function handlePhotoUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    stopCamera();
    cleanupPreviewUrl();
    const currentSessionId = ++sessionId;

    try {
        activeObjectUrl = URL.createObjectURL(file);
        previewImg.src = activeObjectUrl;

        await new Promise((resolve, reject) => {
            previewImg.onload = resolve;
            previewImg.onerror = () => reject(new Error("Could not decode image"));
        });

        if (currentSessionId !== sessionId) return;

        placeholder.style.display = "none";
        previewImg.style.display = "block";
        clearOverlay();

        setStatus("Scanning photo...", "active");
        const data = await sendFrame(file, file.name || "photo.jpg", currentSessionId);
        if (data && currentSessionId === sessionId) {
            drawDetections(data, previewImg, previewImg.naturalWidth, previewImg.naturalHeight);
            setStatus("Photo scanned");
        }
    } catch (err) {
        if (currentSessionId === sessionId) {
            setStatus(`Upload error: ${err.message}`, "error");
        }
    } finally {
        photoInput.value = "";
    }
}

async function loadRecentPlates() {
    try {
        const res = await fetch("/api/plates");
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const rows = await res.json();

        platesBody.innerHTML = "";
        if (!Array.isArray(rows) || rows.length === 0) {
            const tr = document.createElement("tr");
            const td = document.createElement("td");
            td.colSpan = 5;
            td.className = "empty-row";
            td.textContent = "No plates saved yet.";
            tr.appendChild(td);
            platesBody.appendChild(tr);
            return;
        }

        for (const row of rows) {
            const tr = document.createElement("tr");

            const tdId = document.createElement("td");
            tdId.textContent = row.id ?? "";

            const tdNorm = document.createElement("td");
            const span = document.createElement("span");
            span.className = "plate-badge";
            span.textContent = row.normalizedPlateNumber ?? "";
            tdNorm.appendChild(span);

            const tdRaw = document.createElement("td");
            tdRaw.textContent = row.originalPlateNumber ?? "";

            const dd = String(row.detectionDate ?? "").padStart(2, "0");
            const mm = String(row.detectionMonth ?? "").padStart(2, "0");
            const yyyy = row.detectionYear ?? "";
            const tdDate = document.createElement("td");
            tdDate.textContent = `${dd}/${mm}/${yyyy}`;

            const tdTime = document.createElement("td");
            tdTime.textContent = row.detectionTime ?? "";

            tr.append(tdId, tdNorm, tdRaw, tdDate, tdTime);
            platesBody.appendChild(tr);
        }
    } catch (err) {
        setStatus(`Failed to load DB rows: ${err.message}`, "error");
    }
}

startBtn.addEventListener("click", startCamera);
stopBtn.addEventListener("click", stopCamera);
switchBtn.addEventListener("click", () => {
    facingMode = facingMode === "environment" ? "user" : "environment";
    startCamera();
});
photoInput.addEventListener("change", handlePhotoUpload);
refreshBtn.addEventListener("click", loadRecentPlates);
window.addEventListener("resize", () => {
    if (lastDrawState) {
        drawDetections(
            lastDrawState.data,
            lastDrawState.mediaEl,
            lastDrawState.naturalW,
            lastDrawState.naturalH
        );
    }
});

loadRecentPlates();