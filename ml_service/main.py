import re
import cv2
# - Read the car image.
# - Crop the number plate detected by YOLO.
# - Resize the cropped plate.
# - Improve image quality before sending it to OCR.
from fast_plate_ocr import LicensePlateRecognizer
# OCR is technology that extracts text from images.
import numpy as np
from ultralytics import YOLO
from fastapi import FastAPI, File, HTTPException, UploadFile

app=FastAPI(title="Vehicle number plate detector",version="1.0.0")

# Load your trained detector and OCR reader once
detector = YOLO("best.pt")
ocr_model = LicensePlateRecognizer("cct-s-v2-global-model")


ALPHA_TO_NUM = {
    "A": "1",
    "B": "8",
    "C": "0",
    "D": "0",
    "E": "3",
    "F": "7",
    "G": "6",
    "H": "4",
    "I": "1",
    "J": "1",
    "L": "1",
    "O": "0",
    "P": "9",
    "Q": "0",
    "R": "8",
    "S": "5",
    "T": "7",
    "U": "0",
    "Y": "4",
    "Z": "2",
}

NUM_TO_ALPHA = {
    "0": "U",
    "1": "H",
    "2": "Z",
    "3": "E",
    "4": "A",
    "5": "S",
    "6": "G",
    "7": "T",
    "8": "B",
    "9": "P",
}



def normalize_plate(raw_text: str) -> str:
    
    cleaned = re.sub(r"[^A-Z0-9]", "", raw_text.upper())
    
    # Strip leading 'IND' sticker text if OCR picks it up
    if cleaned.startswith("IND") and len(cleaned) > 10:
        cleaned = cleaned[3:]

    # Standard format: 2 letters (state) + 2 digits (RTO) + 1-3 letters + 4 digits
    if 8 <= len(cleaned) <= 11:
        chars = list(cleaned)   # AB -> ['A','B']
        for i in (0, 1):  # State code must be letters
            chars[i] = NUM_TO_ALPHA.get(chars[i], chars[i])
        for i in (2, 3):  # District code must be digits
            chars[i] = ALPHA_TO_NUM.get(chars[i], chars[i])
        # Middle positions -> Series code (must be letters)
        for i in range(4, len(chars) - 4):
            chars[i] = NUM_TO_ALPHA.get(chars[i], chars[i])
        for i in range(len(chars) - 4, len(chars)):  # Last 4 characters must be digits
            chars[i] = ALPHA_TO_NUM.get(chars[i], chars[i])
        cleaned = "".join(chars)

    return cleaned

@app.get("/health")
def heath_check():
    return {"Status":"OK"}

# - File() tells FastAPI that the parameter should come from an uploaded file in the HTTP request.
# - ... (Ellipsis) means this parameter is required.
@app.post("/detect_plate")
async def detect_plate(file: UploadFile = File(...)):
    contents=await file.read()
    np_arr=np.frombuffer(contents,np.uint8)  
    frame=cv2.imdecode(np_arr,cv2.IMREAD_COLOR)
    # cv2.IMREAD_COLOR forces OpenCV to standardize every upload into a 
    # consistent (height, width, 3) NumPy array so the rest of the pipeline never crashes:
    
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid or unreadable image file.")
    
    height, width, _ = frame.shape
    results = detector.predict(frame, imgsz=640, conf=0.45, verbose=False)[0]
    
    detections = []
    for box in results.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])

        pad_x = int((x2 - x1) * 0.05)
        pad_y = int((y2 - y1) * 0.08)
        crop = frame[
            max(0, y1 - pad_y):min(height, y2 + pad_y),
            max(0, x1 - pad_x):min(width, x2 + pad_x),
        ]

        if crop.size == 0:
            continue
        
        predictions = ocr_model.run(crop, return_confidence=True)
        if predictions:
            raw_text = predictions[0].plate
            if predictions[0].char_probs is not None:
                ocr_conf = float(np.mean(predictions[0].char_probs))
            else:
                ocr_conf = 0.0
        else:
            raw_text = ""
            ocr_conf = 0.0
            
        plate_number = normalize_plate(raw_text)
        
        detections.append({
            "plateNumber": plate_number,
            "rawText": raw_text,
            "detectionConfidence": round(float(box.conf[0]), 4),
            "ocrConfidence": round(ocr_conf, 4),
            "bbox": [x1, y1, x2, y2],
        })
        
    return {
        "imageWidth": width,
        "imageHeight": height,
        "detections": detections,
    }
