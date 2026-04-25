const video = document.getElementById("cameraPreview");
const cameraBtn = document.getElementById("cameraBtn");
const metricsToggleBtn = document.getElementById("metricsToggleBtn");
const metricsContent = document.getElementById("metricsContent");
const statusText = document.getElementById("status");
const fpsValue = document.getElementById("fpsValue");
const netTypeValue = document.getElementById("netTypeValue");
const downlinkValue = document.getElementById("downlinkValue");
const cpuValue = document.getElementById("cpuValue");
const ramValue = document.getElementById("ramValue");
const heapValue = document.getElementById("heapValue");
const cpuLoadValue = document.getElementById("cpuLoadValue");
const visionStreamValue = document.getElementById("visionStreamValue");
const visionFpsValue = document.getElementById("visionFpsValue");
const visionModeValue = document.getElementById("visionModeValue");
const visionGestureValue = document.getElementById("visionGestureValue");
const visionFingersValue = document.getElementById("visionFingersValue");
const visionTaskValue = document.getElementById("visionTaskValue");
const visionOptionValue = document.getElementById("visionOptionValue");
const visionOptionIndexValue = document.getElementById("visionOptionIndexValue");
const visionOptionLabelsValue = document.getElementById("visionOptionLabelsValue");
const visionZoomValue = document.getElementById("visionZoomValue");
const visionRotationValue = document.getElementById("visionRotationValue");
const visionAiStateValue = document.getElementById("visionAiStateValue");
const visionAiQueueValue = document.getElementById("visionAiQueueValue");
const visionSafeGesturesValue = document.getElementById("visionSafeGesturesValue");
const visionUnsafeGesturesValue = document.getElementById("visionUnsafeGesturesValue");
const visionLastActionValue = document.getElementById("visionLastActionValue");
const visionLastResponseValue = document.getElementById("visionLastResponseValue");
const visionLastErrorValue = document.getElementById("visionLastErrorValue");
const visionOverlayTextValue = document.getElementById("visionOverlayTextValue");

let stream = null;
let frameCount = 0;
let lastFpsTime = performance.now();
let monitorIntervalId = null;

async function startCamera() {
    if (stream) {
        statusText.textContent = "La camara ya esta encendida.";
        return;
    }

    try {
        stream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: false,
        });
        video.srcObject = stream;
        cameraBtn.textContent = "Apagar camara";
        statusText.textContent = "Camara encendida correctamente.";
        startFrameCounter();
    } catch (error) {
        statusText.textContent =
            "No se pudo acceder a la camara. Revisa los permisos del navegador.";
    }
}

function stopCamera() {
    if (!stream) {
        statusText.textContent = "La camara ya esta apagada.";
        return;
    }

    stream.getTracks().forEach((track) => track.stop());
    stream = null;
    video.srcObject = null;
    cameraBtn.textContent = "Encender camara";
    statusText.textContent = "Camara apagada.";
    fpsValue.textContent = "0";
}

async function toggleCamera() {
    if (stream) {
        stopCamera();
        return;
    }
    await startCamera();
}

function startFrameCounter() {
    const hasVideoFrameCallback = "requestVideoFrameCallback" in HTMLVideoElement.prototype;
    if (!hasVideoFrameCallback) {
        return;
    }

    const onFrame = () => {
        if (!stream) {
            return;
        }
        frameCount += 1;
        video.requestVideoFrameCallback(onFrame);
    };
    video.requestVideoFrameCallback(onFrame);
}

function updateFps() {
    const now = performance.now();
    const elapsed = (now - lastFpsTime) / 1000;
    if (elapsed >= 1) {
        const fps = Math.round(frameCount / elapsed);
        fpsValue.textContent = String(fps);
        frameCount = 0;
        lastFpsTime = now;
    }
}

function updateNetworkMetrics() {
    const connection =
        navigator.connection ||
        navigator.mozConnection ||
        navigator.webkitConnection;

    if (!connection) {
        netTypeValue.textContent = "No disponible";
        downlinkValue.textContent = "No disponible";
        return;
    }

    netTypeValue.textContent = connection.effectiveType || "Desconocido";
    downlinkValue.textContent = connection.downlink
        ? `${connection.downlink} Mbps`
        : "No disponible";
}

function updateHardwareMetrics() {
    cpuValue.textContent = navigator.hardwareConcurrency
        ? `${navigator.hardwareConcurrency} nucleos`
        : "No disponible";
    ramValue.textContent = navigator.deviceMemory
        ? `${navigator.deviceMemory} GB aprox`
        : "No disponible";

    const memory = performance.memory;
    if (!memory) {
        heapValue.textContent = "No disponible";
        return;
    }

    const usedMb = (memory.usedJSHeapSize / 1024 / 1024).toFixed(1);
    const totalMb = (memory.jsHeapSizeLimit / 1024 / 1024).toFixed(1);
    heapValue.textContent = `${usedMb} / ${totalMb} MB`;
}

let lastTick = performance.now();
function updateCpuLoadEstimate() {
    const now = performance.now();
    const drift = Math.max(0, now - lastTick - 1000);
    lastTick = now;
    const load = Math.min(100, Math.round((drift / 1000) * 100));
    cpuLoadValue.textContent = `${load}%`;
}

async function updateVisionMetrics() {
    try {
        const response = await fetch("/vision_status", { cache: "no-store" });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        const safeGestures = Array.isArray(data.safe_activation_gestures)
            ? data.safe_activation_gestures
            : [];
        const unsafeGestures = Array.isArray(data.unsafe_activation_gestures)
            ? data.unsafe_activation_gestures
            : [];
        const optionLabels = Array.isArray(data.option_labels) ? data.option_labels : [];

        visionStreamValue.textContent = data.stream_active ? "Activo" : "Inactivo";
        visionFpsValue.textContent = Number(data.fps || 0).toFixed(1);
        visionModeValue.textContent = data.mode || "-";
        visionGestureValue.textContent = data.gesture || "-";
        visionFingersValue.textContent = data.fingers || "-";
        visionTaskValue.textContent = data.task_state || "-";
        visionOptionValue.textContent = data.selected_option || "-";
        visionOptionIndexValue.textContent = String(data.option_index ?? 0);
        visionOptionLabelsValue.textContent = optionLabels.length ? optionLabels.join(", ") : "-";
        visionZoomValue.textContent = `${Number(data.zoom_level || 1).toFixed(1)}x`;
        visionRotationValue.textContent = `${Math.round(Number(data.rotation_deg || 0))}°`;
        visionAiStateValue.textContent = data.ai_busy ? "ocupada" : "lista";
        visionAiQueueValue.textContent = String(data.ai_pending_requests || 0);
        visionSafeGesturesValue.textContent = safeGestures.length ? safeGestures.join(", ") : "-";
        visionUnsafeGesturesValue.textContent = unsafeGestures.length ? unsafeGestures.join(", ") : "-";
        visionLastActionValue.textContent = data.last_action || "-";
        visionLastResponseValue.textContent = data.last_response || "-";
        visionLastErrorValue.textContent = data.last_error || "-";
        visionOverlayTextValue.textContent = data.show_overlay_text ? "Activado" : "Desactivado";
    } catch (error) {
        visionStreamValue.textContent = "Error";
        visionLastErrorValue.textContent = "No se pudo leer /vision_status.";
    }
}

async function startMetricsMonitor() {
    await updateVisionMetrics();
    updateNetworkMetrics();
    updateHardwareMetrics();
    updateCpuLoadEstimate();

    if (monitorIntervalId) {
        clearInterval(monitorIntervalId);
    }
    monitorIntervalId = setInterval(() => {
        void updateVisionMetrics();
        updateFps();
        updateNetworkMetrics();
        updateHardwareMetrics();
        updateCpuLoadEstimate();
    }, 1000);
}

function toggleMetricsPanel() {
    const isOpen = metricsContent.classList.toggle("open");
    metricsToggleBtn.setAttribute("aria-expanded", String(isOpen));
}

// No activamos la cámara del navegador porque ahora usamos el stream de Flask.
// cameraBtn.addEventListener("click", toggleCamera);

metricsToggleBtn.addEventListener("click", toggleMetricsPanel);

window.addEventListener("load", () => {
    statusText.textContent = "Transmitiendo desde el servidor...";
    cameraBtn.textContent = "Cámara remota activa";
    cameraBtn.disabled = true;

    startMetricsMonitor();
});
