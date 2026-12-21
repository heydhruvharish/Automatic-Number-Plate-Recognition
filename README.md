# ANPR – Automatic Number Plate Recognition System

A full-stack web application that detects and reads **Indian vehicle license plates** in real time using a phone or laptop camera, normalizes the recognized text, and automatically saves results to a MySQL database.

**Live Demo:** https://automatic-number-plate-recognizer-a0564796.up.railway.app/

---

## Features
- **Live Camera Scanning:** Responsive web interface using the HTML5 `getUserMedia` API (supports mobile rear camera and desktop webcams).
- **Photo Upload:** Upload a clear image of a vehicle to detect and log plates manually.
- **Custom YOLO Plate Detection (India-Specific):** Trained exclusively on annotated **Indian number plate** images to accurately locate plates and support reliable **Indian plate format normalization**.
- **Lightweight Production Inference:** Migrated from PyTorch/Ultralytics (`best.pt`) to **ONNX Runtime** (`best.onnx` + `fast-plate-ocr[onnx]`) to stay within Railway's 512 MB RAM limit.
- **Database Persistence:** Automatically stores detected plate numbers and displays recent scans via MySQL.

---

## Tech Stack
- **Backend & Web UI:** Spring Boot (`backend_service`)
- **ML Inference Service:** FastAPI + ONNX Runtime (`ml_service`)
- **Model Training:** YOLO (Ultralytics / PyTorch)
- **OCR:** `fast-plate-ocr` (ONNX)
- **Database:** MySQL
- **Containerization & Hosting:** Docker & Railway

---

## Project Structure
```text
├── backend_service/      # Spring Boot API, frontend UI & MySQL integration
│   ├── src/
│   ├── Dockerfile
│   └── ...
├── ml_service/           # FastAPI server for plate detection & OCR
│   ├── main.py
│   ├── best.onnx         # Exported YOLO detection model for production
│   ├── requirements.txt
│   └── Dockerfile
└── README.md
