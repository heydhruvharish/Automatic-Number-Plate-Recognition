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

#TESTING FUNCTION START
def read_plates(image_path: str):
    frame = cv2.imread(image_path) #NumPy array 
    if frame is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    h, w, _ = frame.shape #(height, width, channels)
    results = detector.predict(frame, imgsz=640, conf=0.5, verbose=False)[0]

    # 1. results.boxes contains all the bounding boxes detected by YOLO.
    # 2. enumerate() allows us to access both the index and the bounding box.
    # 3. idx represents the detection number, starting from 0.
    # 4. box contains information about one detected number plate, including its coordinates and confidence score.
    # 5. The loop repeats once for every detected number plate.
    for idx, box in enumerate(results.boxes):
        # 1. map(int, ...) converts the coordinate values into integers because image slicing requires integer indices.
        # 2. x1, y1 represent the top-left corner, while x2, y2 represent the bottom-right corner.
        # 3. These four coordinates tell us exactly where the number plate is located in the original image.
        x1, y1, x2, y2 = map(int, box.xyxy[0])

        # Adding 5% padding so edge characters are not clipped
        pad_x = int((x2 - x1) * 0.05) #width
        pad_y = int((y2 - y1) * 0.08) #height
        
        #frams[row(y1:y2),columns(x1:x2)]
        crop = frame[max(0, y1 - pad_y):min(h, y2 + pad_y), max(0, x1 - pad_x):min(w, x2 + pad_x)]

        processed = preprocess_crop(crop)
        
        #Saving the image in the computer
        cv2.imwrite(f"cropped_plate_{idx}.jpg", processed)
        
        # 1. reader.readtext() tells EasyOCR to detect and recognize text in an image.
        # 2. processed is the enhanced, grayscale number-plate image we prepared earlier.
        # 3. allowlist restricts recognition to uppercase letters (A–Z) and digits (0–9).
        # 4. detail=1 asks EasyOCR to return detailed information: text location, recognized text, 
        # and confidence score.
        ocr_results = reader.readtext(
            processed,
            allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
            detail=1,
        )

        # Sort left-to-right (and top-to-bottom for 2-line plates)
        #Example : 
        #names.sort(key=len) names are sorted based on their length
        #lambda x: x * 2 (Take x ,multiply by 2 ,return it)
        # item = (
        #     [[100, 20], [200, 20], [200, 50], [100, 50]],
        #     "MH 12",
        #     0.95
        # )
        ocr_results.sort(key=lambda item: (round(item[0][0][1] / 25), item[0][0][0])) #First sort y co ord then x
        #(In images ,y axis is inverted)

        raw_text = "".join(item[1] for item in ocr_results) #Got the number plate in string format
        plate_number = normalize_plate(raw_text)
        
        #item = (bounding_box, recognized_text, confidence) Eg.item = (coordinates, "MH12", 0.95)
        ocr_conf = float(np.mean([item[2] for item in ocr_results])) if ocr_results else 0.0

        print(f"Plate #{idx + 1}: {plate_number} (raw: '{raw_text}')")
        print(f"  YOLO conf: {float(box.conf[0]):.2f} | OCR conf: {ocr_conf:.2f}")
#TESTING FUNCTION END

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
        
        predictions = ocr_model.run(crop)
        predictions = ocr_model.run(crop, return_confidence=True)
        if predictions:
            raw_text = predictions[0].plate
            ocr_conf = (
                float(np.mean(predictions[0].char_probs))
                if predictions[0].char_probs is not None
                else 0.0
            )
        else:
            raw_text = ""
            ocr_conf = 0.0
        plate_number = normalize_plate(raw_text)
        
        detections.append({
            "plateNumber": plate_number,
            "rawText": raw_text,
            "detectionConfidence": round(float(box.conf[0]), 4),
            "bbox": [x1, y1, x2, y2],
        })
        
    return {
        "imageWidth": width,
        "imageHeight": height,
        "detections": detections,
    }
