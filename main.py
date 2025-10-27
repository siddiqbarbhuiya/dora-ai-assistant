import os
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from speech_to_text import transcribe_with_groq
from ai_agent import ask_agent
from dotenv import load_dotenv
import shutil
import uuid
import re

def get_audio_filepath():
    return f"audio_{uuid.uuid4().hex}.mp3"

def get_image_filepath():
    return f"image_{uuid.uuid4().hex}.jpg"

def needs_vision(query: str) -> bool:
    vision_keywords = [
        "see", "look", "wearing", "in the photo", "in the picture", "who do you", "detect", "glasses", "face", "color", "appearance", "photo", "picture", "visible",
        "holding", "hand", "what is this", "object", "show me", "describe", "what do you see"
    ]
    return any(k in query.lower() for k in vision_keywords)

def dedupe_sentences(text: str) -> str:
    raw = re.split(r"[.!?\n]+", text)
    seen = set()
    result = []
    for s in raw:
        s_clean = s.strip().lower()
        if len(s_clean) < 2:
            continue
        if s_clean not in seen:
            result.append(s.strip())
            seen.add(s_clean)
    return '. '.join(result) + ('.' if result else '')

load_dotenv()

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.post("/api/chat")
async def chat_api(text: str = Form(...), image: UploadFile = None):
    '''Chat endpoint. Optionally receives an image.'''
    use_vision = needs_vision(text)
    image_path = None
    if image and use_vision:
        image_path = get_image_filepath()
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
    response = ask_agent(user_query=text, image_path=image_path if use_vision else None)
    response = dedupe_sentences(response)
    return {"response": response}  # No audio

@app.post("/api/audio")
async def audio_upload(file: UploadFile = File(...)):
    filepath = get_audio_filepath()
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    text = transcribe_with_groq(filepath)
    return {"transcript": text}

@app.get("/api/audio/{audio_file}")
async def serve_audio(audio_file: str):
    path = audio_file if os.path.exists(audio_file) else f"./{audio_file}"
    return FileResponse(path, media_type="audio/mp3")

