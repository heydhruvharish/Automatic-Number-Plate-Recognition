import re
import cv2
import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, File, HTTPException, UploadFile
from fast_plate_ocr import LicensePlateRecognizer

app = FastAPI(title="ANPR Vision Service", version="3.0.0")

sess_opts = ort.SessionOptions()
sess_opts.enable_cpu_mem_arena = False
sess_opts.intra_op_num_threads = 1
detector_session = ort.InferenceSession(
    "best.onnx",
    sess_options=sess_opts,
    providers=["CPUExecutionProvider"],
)
input_name = detector_session.get_inputs()[0].name
ocr_model = LicensePlateRecognizer("cct-s-v2-global-model")

ALPHA_TO_NUM = {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8"}
NUM_TO_ALPHA = {"0": "O", "1": "I", "2": "Z", "5": "S", "8": "B"}


def normalize_plate(raw_text: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9]", "", raw_text.upper())
    if cleaned.startswith("IND") and len(cleaned) > 10:
        cleaned = cleaned[3:]

    if 8 <= len(cleaned) <= 11:
        chars = list(cleaned)
        for i in (0, 1):
            chars[i] = NUM_TO_ALPHA.get(chars[i], chars[i])
        for i in (2, 3):
            chars[i] = ALPHA_TO_NUM.get(chars[i], chars[i])
        for i in range(len(chars) - 4, len(chars)):
            chars[i] = ALPHA_TO_NUM.get(chars[i], chars[i])
        cleaned = "".join(chars)

    return cleaned


def letterbox(img: np.ndarray, size: int = 640):
    h, w = img.shape[:2]
    scale = min(size / w, size / h)
    new_w, new_h = int(round(w * scale)), int(round(h * scale))
    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

    pad_w, pad_h = (size - new_w) / 2.0, (size - new_h) / 2.0
    top, bottom = int(round(pad_h - 0.1)), int(round(pad_h + 0.1))
    left, right = int(round(pad_w - 0.1)), int(round(pad_w + 0.1))

    padded = cv2.copyMakeBorder(
        resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114)
    )
    return padded, scale, left, top


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/detect_plate")
async def detect_plate(file: UploadFile = File(...)):
    contents = await file.read()
    frame = cv2.imdecode(np.frombuffer(contents, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid or unreadable image file.")

    height, width = frame.shape[:2]
    padded, scale, left, top = letterbox(frame, 640)
    blob = np.transpose(cv2.cvtColor(padded, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0, (2, 0, 1))[np.newaxis, ...]

    preds = np.squeeze(detector_session.run(None, {input_name: blob})[0], axis=0).T
    confs = np.max(preds[:, 4:], axis=1)
    mask = confs >= 0.30
    preds, confs = preds[mask], confs[mask]

    boxes_xywh, scores = [], []
    for row, conf in zip(preds, confs):
        cx, cy, bw, bh = row[:4]
        x1 = max(0, min(width, int(round((cx - bw / 2.0 - left) / scale))))
        y1 = max(0, min(height, int(round((cy - bh / 2.0 - top) / scale))))
        x2 = max(0, min(width, int(round((cx + bw / 2.0 - left) / scale))))
        y2 = max(0, min(height, int(round((cy + bh / 2.0 - top) / scale))))
        if x2 > x1 and y2 > y1:
            boxes_xywh.append([x1, y1, x2 - x1, y2 - y1])
            scores.append(float(conf))

    indices = cv2.dnn.NMSBoxes(boxes_xywh, scores, score_threshold=0.30, nms_threshold=0.45)
    detections = []

    if len(indices) > 0:
        for idx in np.array(indices).flatten():
            bx, by, bw, bh = boxes_xywh[idx]
            x1, y1, x2, y2 = bx, by, bx + bw, by + bh

            pad_x, pad_y = int(bw * 0.03), int(bh * 0.05)
            crop = frame[
                max(0, y1 - pad_y):min(height, y2 + pad_y),
                max(0, x1 - pad_x):min(width, x2 + pad_x),
            ]
            if crop.size == 0:
                continue

            predictions = ocr_model.run(crop, return_confidence=True)
            if predictions:
                raw_text = predictions[0].plate
                ocr_conf = (
                    float(np.mean(predictions[0].char_probs))
                    if predictions[0].char_probs is not None
                    else 0.0
                )
            else:
                raw_text, ocr_conf = "", 0.0

            detections.append({
                "plateNumber": normalize_plate(raw_text),
                "rawText": raw_text,
                "detectionConfidence": round(scores[idx], 4),
                "ocrConfidence": round(ocr_conf, 4),
                "bbox": [x1, y1, x2, y2],
            })

    return {"imageWidth": width, "imageHeight": height, "detections": detections}