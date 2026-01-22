"""
Real-time Norwegian to English Translation Server
Uses WebSockets for streaming audio, Whisper for STT, and translation APIs
"""

import asyncio
import json
import logging
import os
import tempfile
import wave
from datetime import datetime
from typing import Optional

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

# Optional imports - will gracefully degrade if not available
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    print("⚠️  OpenAI Whisper not installed. Install with: pip install openai-whisper")

try:
    from deep_translator import GoogleTranslator
    TRANSLATOR_AVAILABLE = True
except ImportError:
    TRANSLATOR_AVAILABLE = False
    print("⚠️  deep-translator not installed. Install with: pip install deep-translator")

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="Norwegian to English Real-time Translator",
    description="Real-time speech translation from Norwegian to English",
    version="1.0.0"
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
whisper_model = None
translator = None


class TranslationEngine:
    """Handles speech-to-text and translation"""

    def __init__(self, whisper_model_size: str = "base", use_openai_api: bool = False):
        self.whisper_model = None
        self.translator = None
        self.use_openai_api = use_openai_api
        self.openai_client = None

        # Initialize Whisper
        if use_openai_api and OPENAI_AVAILABLE:
            self.openai_client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            logger.info("Using OpenAI API for transcription")
        elif WHISPER_AVAILABLE:
            logger.info(f"Loading Whisper model: {whisper_model_size}")
            self.whisper_model = whisper.load_model(whisper_model_size)
            logger.info("Whisper model loaded successfully")
        else:
            logger.warning("No speech-to-text engine available!")

        # Initialize translator
        if TRANSLATOR_AVAILABLE:
            self.translator = GoogleTranslator(source='no', target='en')
            logger.info("Google Translator initialized")
        else:
            logger.warning("No translator available!")

    async def transcribe_audio(self, audio_data: bytes, sample_rate: int = 16000) -> Optional[str]:
        """Transcribe audio to Norwegian text"""
        try:
            # Save audio to temporary file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_path = tmp_file.name

                # Write WAV file
                with wave.open(tmp_path, 'wb') as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)  # 16-bit
                    wav_file.setframerate(sample_rate)
                    wav_file.writeframes(audio_data)

            # Transcribe
            if self.use_openai_api and self.openai_client:
                with open(tmp_path, "rb") as audio_file:
                    transcript = self.openai_client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language="no"
                    )
                text = transcript.text
            elif self.whisper_model:
                result = self.whisper_model.transcribe(
                    tmp_path,
                    language="no",
                    fp16=False
                )
                text = result["text"].strip()
            else:
                text = None

            # Cleanup
            os.unlink(tmp_path)

            return text if text else None

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return None

    def translate_text(self, norwegian_text: str) -> Optional[str]:
        """Translate Norwegian text to English"""
        if not norwegian_text or not norwegian_text.strip():
            return None

        try:
            if self.translator:
                return self.translator.translate(norwegian_text)
            elif self.use_openai_api and self.openai_client:
                # Use GPT for translation as fallback
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a translator. Translate the following Norwegian text to English. Only output the translation, nothing else."},
                        {"role": "user", "content": norwegian_text}
                    ],
                    max_tokens=500
                )
                return response.choices[0].message.content
            else:
                return f"[Translation unavailable] {norwegian_text}"
        except Exception as e:
            logger.error(f"Translation error: {e}")
            return None


class AudioBuffer:
    """Manages audio buffering for chunked processing"""

    def __init__(self, sample_rate: int = 16000, chunk_duration: float = 3.0):
        self.sample_rate = sample_rate
        self.chunk_duration = chunk_duration
        self.buffer = bytearray()
        self.chunk_size = int(sample_rate * chunk_duration * 2)  # 16-bit = 2 bytes per sample

    def add_audio(self, audio_data: bytes) -> Optional[bytes]:
        """Add audio data and return chunk if buffer is full"""
        self.buffer.extend(audio_data)

        if len(self.buffer) >= self.chunk_size:
            chunk = bytes(self.buffer[:self.chunk_size])
            self.buffer = self.buffer[self.chunk_size:]
            return chunk
        return None

    def get_remaining(self) -> Optional[bytes]:
        """Get any remaining audio in buffer"""
        if len(self.buffer) > self.sample_rate:  # At least 0.5 seconds
            chunk = bytes(self.buffer)
            self.buffer = bytearray()
            return chunk
        return None

    def clear(self):
        """Clear the buffer"""
        self.buffer = bytearray()


# Initialize translation engine
engine: Optional[TranslationEngine] = None


@app.on_event("startup")
async def startup_event():
    """Initialize the translation engine on startup"""
    global engine

    # Check for OpenAI API key
    use_openai = bool(os.getenv("OPENAI_API_KEY"))

    # Use smaller model for faster processing, upgrade to "small" or "medium" for better accuracy
    model_size = os.getenv("WHISPER_MODEL", "base")

    engine = TranslationEngine(
        whisper_model_size=model_size,
        use_openai_api=use_openai
    )
    logger.info("Translation engine initialized")


@app.get("/")
async def root():
    """Serve the frontend"""
    return FileResponse("static/index.html")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "whisper_available": WHISPER_AVAILABLE or OPENAI_AVAILABLE,
        "translator_available": TRANSLATOR_AVAILABLE,
        "timestamp": datetime.now().isoformat()
    }


@app.websocket("/ws/translate")
async def websocket_translate(websocket: WebSocket):
    """WebSocket endpoint for real-time translation"""
    await websocket.accept()
    logger.info("Client connected")

    audio_buffer = AudioBuffer(sample_rate=16000, chunk_duration=3.0)

    try:
        while True:
            # Receive audio data
            data = await websocket.receive()

            if "bytes" in data:
                audio_data = data["bytes"]

                # Add to buffer and check if we have enough for processing
                chunk = audio_buffer.add_audio(audio_data)

                if chunk:
                    # Process the chunk
                    await process_and_send(websocket, chunk)

            elif "text" in data:
                message = json.loads(data["text"])

                if message.get("type") == "flush":
                    # Process any remaining audio
                    remaining = audio_buffer.get_remaining()
                    if remaining:
                        await process_and_send(websocket, remaining)

                elif message.get("type") == "clear":
                    audio_buffer.clear()

                elif message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.close()
        except:
            pass


async def process_and_send(websocket: WebSocket, audio_chunk: bytes):
    """Process audio chunk and send translation"""
    global engine

    if not engine:
        return

    # Send processing indicator
    await websocket.send_json({
        "type": "processing",
        "timestamp": datetime.now().isoformat()
    })

    # Transcribe Norwegian speech
    norwegian_text = await engine.transcribe_audio(audio_chunk)

    if norwegian_text:
        # Send transcription
        await websocket.send_json({
            "type": "transcription",
            "text": norwegian_text,
            "language": "no",
            "timestamp": datetime.now().isoformat()
        })

        # Translate to English
        english_text = engine.translate_text(norwegian_text)

        if english_text:
            await websocket.send_json({
                "type": "translation",
                "original": norwegian_text,
                "translated": english_text,
                "source_language": "no",
                "target_language": "en",
                "timestamp": datetime.now().isoformat()
            })
    else:
        await websocket.send_json({
            "type": "silence",
            "timestamp": datetime.now().isoformat()
        })


# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
