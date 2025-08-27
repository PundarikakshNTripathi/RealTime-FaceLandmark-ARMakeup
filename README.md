# Virtual Makeup Application (MediaPipe + OpenCV)

## 📌 Problem Statement

**Original Problem Statement:**
Implement a system to detect live faces with certain landmarks (blinking eyes, eyebrows, lips, cheeks, forehead, etc.) for online beauty and makeup brands.

## 🎯 Solution Overview

This project provides a **real-time virtual makeup system** using **MediaPipe** (for facial landmark detection) and **OpenCV** (for rendering overlays). The system detects a user’s face, identifies landmarks (eyes, lips, cheeks, eyebrows, forehead), and applies virtual makeup filters (lipstick, blush, eyeliner, etc.) in real-time.

We provide two versions:

1. **Local Version (Desktop App):** Runs on your machine using Python + OpenCV.
2. **Web Version (Frontend + Backend):** Users can access it online without installing dependencies, using their webcam directly in the browser.

## ⚙️ How It Works

1. **Face Landmark Detection:** MediaPipe FaceMesh detects \~468 face landmarks in real time.
2. **Overlay Application:** OpenCV draws and fills regions like lips, cheeks, or eyes with virtual makeup shades.
3. **Customization:** Different shades and intensities can be adjusted.
4. **Deployment:** The backend provides processing APIs, while the frontend displays the live webcam output.

## 🖥️ Local Version (Python)

### Requirements

Install dependencies:

```bash
cd local_version
pip install -r requirements.txt
```

### Run the program

```bash
python virtual_makeup.py
```

This opens your webcam and overlays virtual makeup in real time.

## 🌐 Web Version

The web version consists of a **React frontend** and a **FastAPI backend**.

### Backend Setup

In terminal A:

```bash
cd web_version/backend

pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

```

This starts the backend API at `http://localhost:8000/`

Frontend will communicate with the backend to apply makeup filters on webcam input.

### Frontend Setup

In terminal B:

```bash
cd web_version/frontend
npm install
npm run dev
```

This starts the frontend at `http://localhost:3000/`

## 🚀 Tech Stack

* **Face Detection & Landmarks:** [MediaPipe](https://developers.google.com/mediapipe)
* **Image Processing:** [OpenCV](https://opencv.org/)
* **Frontend:** React.js
* **Backend:** FastAPI (Python)
* **Deployment ( To be added later):** Vercel (Frontend), Render/Railway (Backend)

## 📊 Features

* Real-time face detection & landmark extraction
* Virtual makeup overlays (lipstick, blush, eyeshadow etc.)
* Works locally and online
* Extensible modular code (easy to add new filters)

## 🧪 Future Improvements

* Add more makeup styles
* WebRTC/aiortc integration for **lower latency**
* Lightweight fine-tuned CNN integration for better adaptability

## 📄 License

This project is licensed under a **Research-Only License**.  
It may be used for study and academic research, but redistribution or commercial use requires prior permission.  
See the [LICENSE](./LICENSE) file for details.
