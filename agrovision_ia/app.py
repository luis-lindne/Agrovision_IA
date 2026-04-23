import os
import cv2
import time
import uuid
import threading
from datetime import datetime
from collections import defaultdict
from typing import Iterator

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from ultralytics import YOLO

from services.event_repository import (
    count_events,
    init_db,
    list_capture_paths,
    list_events,
    save_event,
)
from services.monitoring_agent import AGENT_PROFILE
from services.ollama_service import (
    ask_ollama,
    get_ollama_status,
    has_active_chat_requests,
    stream_ollama,
    warmup_ollama,
)
from services.schemas import ChatRequest

# =========================
# CONFIGURACOES
# =========================
MODEL_PATH = "yolov8n.pt"
CONFIDENCE_THRESHOLD = 0.5
ALERT_COOLDOWN_SECONDS = 30.0
TARGET_CLASSES = ["person", "car", "truck", "bus", "motorcycle"]
MIN_CONSECUTIVE_FRAMES = 3


def _load_camera_source() -> int | str:
    raw_source = os.getenv("CAMERA_SOURCE", "0").strip()
    return int(raw_source) if raw_source.isdigit() else raw_source


def _camera_source_type(source: int | str) -> str:
    if isinstance(source, int):
        return "webcam"

    normalized = str(source).lower()
    if normalized.startswith(("rtsp://", "http://", "https://")):
        return "stream"
    return "arquivo"


CAMERA_SOURCE = _load_camera_source()

# =========================
# APP
# =========================
app = FastAPI(title="AgroVision AI")

os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("static/captures", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

try:
    model = YOLO(MODEL_PATH)
    print(f"Modelo carregado: {MODEL_PATH}")
except Exception as exc:
    model = None
    print(f"Erro ao carregar modelo {MODEL_PATH}: {exc}")
    print("A aplicacao continuara rodando sem deteccoes.")

last_frame = None
last_frame_lock = threading.Lock()

camera_status = {
    "online": False,
    "source": CAMERA_SOURCE,
    "source_type": _camera_source_type(CAMERA_SOURCE),
}
camera_status_lock = threading.Lock()

detection_state = defaultdict(int)
last_alert_time = defaultdict(lambda: 0.0)


def _set_camera_online(is_online: bool) -> None:
    with camera_status_lock:
        camera_status["online"] = is_online


def _camera_snapshot() -> dict:
    with camera_status_lock:
        return dict(camera_status)


def draw_box(frame, x1, y1, x2, y2, label, conf):
    text = f"{label} {conf:.2f}"
    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(
        frame,
        text,
        (x1, max(20, y1 - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 0),
        2,
    )


def should_alert(label: str):
    now = time.time()
    return (now - last_alert_time[label]) > ALERT_COOLDOWN_SECONDS


def process_stream():
    global last_frame

    cap = cv2.VideoCapture(CAMERA_SOURCE)

    if not cap.isOpened():
        _set_camera_online(False)
        print("Erro ao abrir camera.")
        return

    print("Camera iniciada com sucesso.")

    while True:
        ok, frame = cap.read()
        if not ok:
            _set_camera_online(False)
            time.sleep(1)
            continue

        _set_camera_online(True)

        if model is None:
            with last_frame_lock:
                last_frame = frame.copy()
            time.sleep(0.05)
            continue

        results = model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)

        found_labels_in_frame = set()
        best_conf_by_label = {}

        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue

            for box in boxes:
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                label = model.names[cls_id]

                if label not in TARGET_CLASSES:
                    continue

                found_labels_in_frame.add(label)

                if label not in best_conf_by_label or conf > best_conf_by_label[label]:
                    best_conf_by_label[label] = conf

                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                draw_box(frame, x1, y1, x2, y2, label, conf)

        for label in TARGET_CLASSES:
            if label in found_labels_in_frame:
                detection_state[label] += 1
            else:
                detection_state[label] = 0

        for label in found_labels_in_frame:
            if detection_state[label] >= MIN_CONSECUTIVE_FRAMES and should_alert(label):
                event_id = str(uuid.uuid4())[:8]
                filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{label}_{event_id}.jpg"
                filepath = os.path.join("static/captures", filename)

                cv2.imwrite(filepath, frame)
                image_path = f"/static/captures/{filename}"

                confidence = best_conf_by_label.get(label, 0.0)
                save_event(event_id, label, confidence, image_path)

                last_alert_time[label] = time.time()
                print(f"[ALERTA] {label} detectado. Evidencia salva em {filepath}")

        with last_frame_lock:
            last_frame = frame.copy()

        time.sleep(0.05)


def frame_generator() -> Iterator[bytes]:
    while True:
        with last_frame_lock:
            frame = None if last_frame is None else last_frame.copy()

        if frame is None:
            time.sleep(0.1)
            continue

        success, buffer = cv2.imencode(".jpg", frame)
        if not success:
            time.sleep(0.05)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
        )
        time.sleep(0.05)


@app.on_event("startup")
def startup_event():
    init_db()
    threading.Thread(target=process_stream, daemon=True).start()
    threading.Thread(target=warmup_ollama, daemon=True).start()


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    events = list_events(20)
    captures = list_capture_paths(12)
    latest_event = events[0] if events else None
    camera_snapshot = _camera_snapshot()
    ollama_status = get_ollama_status()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "events": events,
            "captures": captures,
            "latest_event": latest_event,
            "total_events": count_events(),
            "camera_online": camera_snapshot["online"],
            "camera_status": camera_snapshot,
            "ollama_status": ollama_status,
            "agent_profile": AGENT_PROFILE,
        },
    )


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "AgroVision AI",
        "camera": _camera_snapshot(),
        "ollama": get_ollama_status(),
        "chat_requests_in_flight": has_active_chat_requests(),
    }


@app.get("/events")
def get_events():
    return JSONResponse(content=list_events(50))


@app.get("/frame")
def get_frame():
    global last_frame

    with last_frame_lock:
        if last_frame is None:
            return JSONResponse(
                content={"message": "Ainda sem frame disponivel."},
                status_code=503,
            )

        success, buffer = cv2.imencode(".jpg", last_frame)
        if not success:
            return JSONResponse(
                content={"message": "Erro ao converter frame."},
                status_code=500,
            )

        return Response(content=buffer.tobytes(), media_type="image/jpeg")


@app.get("/video_feed")
def video_feed():
    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.get("/api/ollama/status")
def ollama_status():
    return JSONResponse(content=get_ollama_status())


@app.post("/api/chat")
def chat(payload: ChatRequest):
    message = payload.message.strip()
    if not message:
        return JSONResponse(
            content={"message": "Informe uma pergunta para o agente."},
            status_code=400,
        )

    try:
        answer, _messages = ask_ollama(message, payload.history)
        return JSONResponse(
            content={
                "answer": answer,
                "agent": AGENT_PROFILE.name,
            }
        )
    except RuntimeError as exc:
        return JSONResponse(content={"message": str(exc)}, status_code=503)


@app.post("/api/chat/stream")
def chat_stream(payload: ChatRequest):
    message = payload.message.strip()
    if not message:
        return JSONResponse(
            content={"message": "Informe uma pergunta para o agente."},
            status_code=400,
        )

    return StreamingResponse(
        stream_ollama(message, payload.history),
        media_type="application/x-ndjson",
    )
