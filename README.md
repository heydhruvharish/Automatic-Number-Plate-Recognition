# ANPR – Automatic Number Plate Detector

A web app that detects and reads vehicle license plates in real time using a phone or laptop camera, and saves the results to a database.

**Live Demo:** https://automatic-number-plate-recognizer-a0564796.up.railway.app/

## Features
- **Live Camera Scanning:** Works on mobile (rear camera) and desktop browsers.
- **Photo Upload:** Upload a clear image of a plate to test or scan manually.
- **Fast & Lightweight AI:** Uses ONNX Runtime (`best.onnx` + `fast-plate-ocr`) to detect plates and read text while keeping memory usage low (under 512 MB RAM).
- **Database Storage:** Automatically saves detected plates to MySQL and displays recent scans.

## Tech Stack
- **Backend & Frontend:** Spring Boot (`backend_service`)
- **ML Service:** FastAPI + ONNX Runtime (`ml_service`)
- **Database:** MySQL
- **Deployment:** Docker & Railway

## Project Structure
```text
├── backend_service/    # Spring Boot API, UI & MySQL integration
├── ml_service/         # FastAPI server running plate detection & OCR
│   ├── main.py
│   ├── best.onnx
│   ├── requirements.txt
│   └── Dockerfile
└── README.md
