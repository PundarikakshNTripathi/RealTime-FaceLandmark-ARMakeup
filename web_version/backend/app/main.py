import os
import time
import io
import base64
import logging
from typing import Optional, Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Header, HTTPException, status, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlmodel import Session, select
import cv2
import numpy as np

from .utils import decode_base64_image, encode_image_to_base64_jpeg, encode_image_to_bytes_jpeg
from .makeup.processing import process_frame
from .models import init_db, User, Screenshot
from passlib.context import CryptContext
from jose import JWTError, jwt

# Logger setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vm-backend")

# Authentication & database configuration
JWT_SECRET = os.getenv("JWT_SECRET", "change_this_dev_secret")
JWT_ALG = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = 60 * 60 * 24   # 1 day
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./db.sqlite3")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
engine = init_db(DATABASE_URL)

# FastAPI app
app = FastAPI(title="Virtual Makeup Backend (FastAPI)")

# Allowing CORS for local/dev testing (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------- Data models (API inputs) -------- #
class RegisterIn(BaseModel):
    username: str
    password: str

class LoginIn(BaseModel):
    username: str
    password: str

# -------- Password helpers -------- #
def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def get_password_hash(password):
    return pwd_context.hash(password)

# -------- JWT helpers -------- #
def create_access_token(data: dict, expires_delta: int = ACCESS_TOKEN_EXPIRE_SECONDS):
    payload = data.copy()
    payload.update({"exp": time.time() + expires_delta})
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)
    return token

def decode_token_to_username(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        return payload.get("sub")
    except JWTError:
        return None
    except Exception:
        return None

# -------- DB helpers -------- #
def get_user_by_username(username: str) -> Optional[User]:
    with Session(engine) as session:
        return session.exec(select(User).where(User.username == username)).first()

# -------- Authentication APIs -------- #
@app.post("/auth/register")
def register(payload: RegisterIn):
    with Session(engine) as session:
        if session.exec(select(User).where(User.username == payload.username)).first():
            raise HTTPException(status_code=400, detail="Username exists")
        user = User(username=payload.username, hashed_password=get_password_hash(payload.password))
        session.add(user)
        session.commit()
        session.refresh(user)
        return {"id": user.id, "username": user.username}

@app.post("/auth/login")
def login(payload: LoginIn):
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == payload.username)).first()
        if not user or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(status_code=400, detail="Invalid credentials")
        token = create_access_token({"sub": user.username})
        return {"access_token": token, "token_type": "bearer"}

# -------- Health check -------- #
@app.get("/health")
def health():
    return {"status": "ok"}

# -------- Image snapshot API -------- #
@app.post("/snapshot")
async def snapshot(image: UploadFile = File(...), authorization: Optional[str] = Header(None)):
    """
    Handles image upload (multipart/form-data).
    - Decodes the uploaded image and applies virtual makeup.
    - If a valid auth token is provided, saves metadata in the database and stores the image.
    - Returns the processed image as JPEG bytes.
    """
    contents = await image.read()
    arr = np.frombuffer(contents, np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise HTTPException(status_code=400, detail="Could not decode image")
    processed = process_frame(bgr, style_idx=0)
    jpg = encode_image_to_bytes_jpeg(processed, quality=90)

    # Save snapshot if token provided
    if authorization:
        token = authorization.split("Bearer ")[-1] if "Bearer " in authorization else authorization
        username = decode_token_to_username(token)
        if username:
            user = get_user_by_username(username)
            if user:
                os.makedirs("screenshots", exist_ok=True)
                fname = f"snap_{int(time.time())}.jpg"
                path = os.path.join("screenshots", fname)
                with open(path, "wb") as f:
                    f.write(jpg)
                with Session(engine) as session:
                    s = Screenshot(user_id=user.id, filename=fname)
                    session.add(s)
                    session.commit()
    return Response(content=jpg, media_type="image/jpeg")

# -------- WebSocket endpoint for live processing -------- #
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    """
    WebSocket API for real-time video frames.
    Client sends JSON messages like:
      { "type": "frame", "frame": "data:image/jpeg;base64,...", "settings": {...} }

    Server replies with:
      { "type": "frame", "frame": "data:image/jpeg;base64,..." }

    Settings can toggle features (lip, eye, brow, blush, forehead) and select style.
    """
    await ws.accept()
    logger.info("WebSocket connected")
    try:
        while True:
            data = await ws.receive_json()
            if not data:
                continue
            if data.get("type") != "frame":
                await ws.send_json({"type": "error", "message": "unsupported message type"})
                continue

            b64 = data.get("frame")
            settings = data.get("settings", {})
            if not b64:
                await ws.send_json({"type": "error", "message": "no frame"})
                continue

            bgr = decode_base64_image(b64)
            if bgr is None:
                await ws.send_json({"type": "error", "message": "invalid image"})
                continue

            # Downscale large frames
            max_w = int(settings.get("max_width", 640))
            h, w = bgr.shape[:2]
            if w > max_w:
                scale = max_w / w
                bgr = cv2.resize(bgr, (int(w * scale), int(h * scale)))

            # Extract makeup settings
            try:
                style_idx = int(settings.get("style_idx", 0))
            except Exception:
                style_idx = 0
            lip = bool(settings.get("lip", True))
            eye = bool(settings.get("eye", True))
            brow = bool(settings.get("brow", True))
            blush = bool(settings.get("blush", True))
            forehead = bool(settings.get("forehead", True))

            # Apply processing
            processed = process_frame(bgr, style_idx, lip, eye, brow, blush, forehead)
            out_b64 = encode_image_to_base64_jpeg(processed, quality=75)
            await ws.send_json({"type": "frame", "frame": out_b64})
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.exception("WS error: %s", e)
        try:
            await ws.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass

# To run locally:
# uvicorn app.main:app --reload