# ANPR – Automatic Number Plate Recognition System

Real-time Automatic Number Plate Recognition (ANPR) web app built with Spring Boot, FastAPI, MySQL, and a custom YOLO model trained on 1,156 Indian number plate images with format normalization. Detects and reads plates from live mobile/desktop cameras or uploaded photos, logs results to MySQL, and runs lightweight ONNX Runtime inference deployed on Railway.

**Live Demo:** https://automatic-number-plate-recognizer-a0564796.up.railway.app/

---

## Features
- **Live Camera Scanning:** Responsive web interface using the HTML5 `getUserMedia` API (supports mobile rear camera and desktop webcams).
- **Photo Upload:** Upload a clear image of a vehicle to detect and log plates manually.
- **Custom YOLO Plate Detection (India-Specific):** Trained exclusively on **1,156 annotated Indian number plate images** to accurately locate plates and support reliable **Indian plate format normalization**.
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
```

---

## Model Training (YOLO)
The license plate detector was built by training a custom YOLO model on **1,156 labeled Indian license plate images** for consistent detection and text normalization:
1. **Dataset Preparation:** Used **1,156 annotated Indian vehicle license plate images** in **YOLOv8 format** from [Roboflow Universe](https://universe.roboflow.com/payals-workspace-gz1ub/indian-number-plate-detection-g7voe/dataset/1) (using only the `train` folder from the downloaded zip file).
2. **Training:** Trained the YOLO model on this 1,156-image dataset to produce the custom weights file (`best.pt`).
3. **Normalization:** Because the model is trained exclusively on Indian number plates, OCR post-processing and format normalization are tailored specifically to standard Indian registration plate formats.
4. **Optimization for Deployment:** Exported `best.pt` to `best.onnx` so the production server can run fast CPU inference with ONNX Runtime instead of loading heavy PyTorch dependencies.

---

## Running Locally
The latest commits on the `main` branch are configured specifically for cloud deployment on Railway (ONNX Runtime, Docker, environment-variable ports, and Railway networking).

To run the original version on your local machine, **use the commit right before the `Changes for deployment` commit**:

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd <your-repo-folder>
   ```
2. **Find the commit before `Changes for deployment`:**
   ```bash
   git log --oneline
   ```
3. **Checkout that earlier commit:**
   ```bash
   git checkout <commit-hash-before-deployment-changes>
   ```
4. **Start the services locally:**
   - **MySQL:** Ensure your local MySQL server is running and update the database credentials in `backend_service/src/main/resources/application.properties` if needed.
   - **ML Service (`ml_service`):**
     ```bash
     cd ml_service
     pip install -r requirements.txt
     uvicorn main:app --host 0.0.0.0 --port 8000
     ```
   - **Backend Service (`backend_service`):**
     ```bash
     cd backend_service
     ./mvnw spring-boot:run
     ```
5. Open `http://localhost:8080` in your browser to use the app locally.

---

## Cloud Deployment (Railway)
In production, the project runs as 3 services on Railway:
1. **MySQL** – Stores detected plate records.
2. **`ml-service`** – Runs FastAPI + ONNX Runtime inside Docker.
3. **`backend-service`** – Serves the frontend UI and Spring Boot API, connecting to both MySQL and `ml-service`.

### Key Environment Variables (`backend-service`)
- `ML_SERVICE_URL` – The URL of `ml-service` (either the private Railway domain or the generated public HTTPS domain). **Note:** Ensure the port in `ML_SERVICE_URL` matches the exact port `ml-service` listens on in Docker / Railway's `PORT` variable (e.g., `8000` or `8080`).
- Database connection variables (`DB_URL`, `DB_USER`, `DB_PASSWORD` / Railway MySQL references).

---

## Future Updates & Improvements
- **Per-User Database:** Each user will have their own isolated database to store and manage their detected license plate records separately.
- **Strict Access Control & Authentication:** Only authenticated, verified, and explicitly allowed/approved users will be permitted to log in and use the system.

---

## Author
**Dhruv Harish**  
Computer Engineering, TSEC (Mumbai)
