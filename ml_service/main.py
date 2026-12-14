import re
import cv2
import easyocr
import numpy as np
from ultralytics import YOLO

# Load your trained detector and OCR reader once
detector = YOLO("best.pt")
reader = easyocr.Reader(["en"], gpu=False)  # Set gpu=True if you have an NVIDIA GPU

ALPHA_TO_NUM = {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8"}
NUM_TO_ALPHA = {"0": "O", "1": "I", "2": "Z", "5": "S", "8": "B"}


def normalize_plate(raw_text: str) -> str:
    """Clean OCR output and fix position-based character confusions."""
    cleaned = re.sub(r"[^A-Z0-9]", "", raw_text.upper())
    # Strip leading 'IND' sticker text if OCR picks it up
    if cleaned.startswith("IND") and len(cleaned) > 10:
        cleaned = cleaned[3:]

    # Standard format: 2 letters (state) + 2 digits (RTO) + 1-3 letters + 4 digits
    if 8 <= len(cleaned) <= 11:
        chars = list(cleaned)
        for i in (0, 1):  # State code must be letters
            chars[i] = NUM_TO_ALPHA.get(chars[i], chars[i])
        for i in (2, 3):  # District code must be digits
            chars[i] = ALPHA_TO_NUM.get(chars[i], chars[i])
        for i in range(len(chars) - 4, len(chars)):  # Last 4 characters must be digits
            chars[i] = ALPHA_TO_NUM.get(chars[i], chars[i])
        cleaned = "".join(chars)

    return cleaned


def preprocess_crop(crop: np.ndarray) -> np.ndarray:
    """Upscale and enhance contrast on the cropped plate for cleaner OCR."""
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    upscaled = cv2.resize(gray, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC)
    denoised = cv2.bilateralFilter(upscaled, 11, 17, 17)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(denoised)


def read_plates(image_path: str):
    frame = cv2.imread(image_path)
    if frame is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    h, w, _ = frame.shape
    results = detector.predict(frame, imgsz=640, conf=0.5, verbose=False)[0]

    for idx, box in enumerate(results.boxes):
        x1, y1, x2, y2 = map(int, box.xyxy[0])

        # Adding 5% padding so edge characters are not clipped
        pad_x = int((x2 - x1) * 0.05)
        pad_y = int((y2 - y1) * 0.08)
        crop = frame[max(0, y1 - pad_y):min(h, y2 + pad_y), max(0, x1 - pad_x):min(w, x2 + pad_x)]

        processed = preprocess_crop(crop)
        cv2.imwrite(f"cropped_plate_{idx}.jpg", processed)

        ocr_results = reader.readtext(
            processed,
            allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
            detail=1,
        )

        # Sort left-to-right (and top-to-bottom for 2-line plates)
        ocr_results.sort(key=lambda item: (round(item[0][0][1] / 25), item[0][0][0]))

        raw_text = "".join(item[1] for item in ocr_results)
        plate_number = normalize_plate(raw_text)
        ocr_conf = float(np.mean([item[2] for item in ocr_results])) if ocr_results else 0.0

        print(f"Plate #{idx + 1}: {plate_number} (raw: '{raw_text}')")
        print(f"  YOLO conf: {float(box.conf[0]):.2f} | OCR conf: {ocr_conf:.2f}")


if __name__ == "__main__":
    read_plates("test_car.jpg")