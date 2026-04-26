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
const visionSenderConnectedValue = document.getElementById("visionSenderConnectedValue");
const visionConnectedSendersValue = document.getElementById("visionConnectedSendersValue");
const visionSenderNameValue = document.getElementById("visionSenderNameValue");
const visionFrameAgeValue = document.getElementById("visionFrameAgeValue");
const visionResolutionValue = document.getElementById("visionResolutionValue");
const visionCameraIndexValue = document.getElementById("visionCameraIndexValue");
const visionJpegQualityValue = document.getElementById("visionJpegQualityValue");
const visionTargetFpsValue = document.getElementById("visionTargetFpsValue");
const visionOverlayTextValue = document.getElementById("visionOverlayTextValue");

let browserFrameCount = 0;
let lastFpsTime = performance.now();
let monitorIntervalId = null;

function startBrowserFrameCounter() {
    const video = document.getElementById("cameraPreview");
    const hasVideoFrameCallback = "requestVideoFrameCallback" in HTMLVideoElement.prototype;
    if (!hasVideoFrameCallback || !video) {
        return;
    }

    const onFrame = () => {
        browserFrameCount += 1;
        video.requestVideoFrameCallback(onFrame);
    };
    video.requestVideoFrameCallback(onFrame);
}

function updateBrowserFps() {
    const now = performance.now();
    const elapsed = (now - lastFpsTime) / 1000;
    if (elapsed >= 1) {
        fpsValue.textContent = String(Math.round(browserFrameCount / elapsed));
        browserFrameCount = 0;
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

        visionStreamValue.textContent = data.stream_active ? "Activo" : "Esperando";
        visionFpsValue.textContent = Number(data.receiver_fps || 0).toFixed(1);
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
        visionSenderConnectedValue.textContent = data.sender_connected ? "Si" : "No";
        visionConnectedSendersValue.textContent = String(data.connected_senders ?? 0);
        visionSenderNameValue.textContent = data.sender_name || "-";
        visionFrameAgeValue.textContent =
            data.last_frame_age_sec == null ? "-" : `${Number(data.last_frame_age_sec).toFixed(1)} s`;
        visionResolutionValue.textContent = `${data.frame_width || 0}x${data.frame_height || 0}`;
        visionCameraIndexValue.textContent = String(data.camera_index ?? 0);
        visionJpegQualityValue.textContent = String(data.jpeg_quality ?? 80);
        visionTargetFpsValue.textContent = String(data.target_fps ?? 0);
        visionOverlayTextValue.textContent = data.show_overlay_text ? "Activado" : "Desactivado";

        statusText.textContent = data.stream_active
            ? "Transmision activa desde sender remoto."
            : "Esperando sender remoto...";
    } catch (error) {
        statusText.textContent = "Sin conexion con estado del servidor.";
        visionStreamValue.textContent = "Error";
        visionLastErrorValue.textContent = "No se pudo leer /vision_status.";
    }
}

function toggleMetricsPanel() {
    const isOpen = metricsContent.classList.toggle("open");
    metricsToggleBtn.setAttribute("aria-expanded", String(isOpen));
}

function startMetricsMonitor() {
    void updateVisionMetrics();
    updateNetworkMetrics();
    updateHardwareMetrics();
    updateCpuLoadEstimate();

    if (monitorIntervalId) {
        clearInterval(monitorIntervalId);
    }
    monitorIntervalId = setInterval(() => {
        void updateVisionMetrics();
        updateBrowserFps();
        updateNetworkMetrics();
        updateHardwareMetrics();
        updateCpuLoadEstimate();
    }, 1000);
}

metricsToggleBtn.addEventListener("click", toggleMetricsPanel);

window.addEventListener("load", () => {
    startBrowserFrameCounter();
    startMetricsMonitor();
});
