import os
import io
from typing import Iterator
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import StreamingResponse, Response
from google.cloud import texttospeech
from pydub import AudioSegment
from dotenv import load_dotenv
import logging
import uuid
from datetime import datetime

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Chirp 3 HD TTS for Vapi",
    description="Google Cloud Chirp 3 HD Text-to-Speech integration for Vapi",
    version="1.0.0"
)

# Load configuration
VAPI_SECRET = os.getenv('VAPI_SECRET')
GOOGLE_CREDENTIALS = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
PROJECT_ID = os.getenv('GOOGLE_CLOUD_PROJECT_ID')

if not VAPI_SECRET:
    raise ValueError("VAPI_SECRET not found in .env file")

if not GOOGLE_CREDENTIALS:
    raise ValueError("GOOGLE_APPLICATION_CREDENTIALS not found in .env file")

# Initialize Google Cloud TTS client
try:
    tts_client = texttospeech.TextToSpeechClient()
    logger.info("✅ Google Cloud TTS client initialized successfully")
except Exception as e:
    logger.error(f"❌ Failed to initialize Google Cloud TTS client: {e}")
    raise

# Chirp 3 HD voice configuration
# You can change these based on your needs
DEFAULT_VOICE = "Aoede"  # Options: Aoede, Puck, Charon, Kore, Fenrir, Leda, Orus, Zephyr
DEFAULT_LANGUAGE = "en-US"  # See supported languages in the guide

def verify_vapi_auth(authorization: str = Header(None)) -> bool:
    """Verify Vapi authentication header"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization format")
    
    token = authorization.replace("Bearer ", "")
    
    if token != VAPI_SECRET:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    
    return True


def synthesize_with_chirp3(
    text: str,
    sample_rate: int = 24000,  # Add sample_rate parameter
    language_code: str = DEFAULT_LANGUAGE,
    voice_name: str = DEFAULT_VOICE,
    request_id: str = None
) -> bytes:
    """
    Synthesize speech using Chirp 3 HD voices
    Returns LINEAR16 PCM directly (no conversion needed)
    
    Args:
        text: Text to synthesize
        sample_rate: Target sample rate (must match Vapi's request)
        language_code: Language code (e.g., 'en-US')
        voice_name: Voice name (e.g., 'Aoede')
        request_id: Request ID for logging
        
    Returns:
        LINEAR16 PCM audio bytes (ready for Vapi)
    """
    try:
        # Construct the full voice name
        full_voice_name = f"{language_code}-Chirp3-HD-{voice_name}"
        
        logger.info(f"[{request_id}] Synthesizing with voice: {full_voice_name}")
        logger.info(f"[{request_id}] Text: {text[:100]}{'...' if len(text) > 100 else ''}")
        
        # Set up synthesis request
        synthesis_input = texttospeech.SynthesisInput(text=text)
        
        voice = texttospeech.VoiceSelectionParams(
            name=full_voice_name,
            language_code=language_code
        )
        
        # Request LINEAR16 format directly at target sample rate
        # This gives us raw PCM that Vapi can use directly - no conversion needed!
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.LINEAR16,
            sample_rate_hertz=sample_rate  # Match Vapi's requested sample rate
        )
        
        # Perform the synthesis
        response = tts_client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config
        )
        
        logger.info(f"[{request_id}] Chirp 3 returned {len(response.audio_content)} bytes of LINEAR16 PCM")
        
        return response.audio_content  # Already in PCM format - no conversion needed!
        
    except Exception as e:
        logger.error(f"[{request_id}] Chirp 3 synthesis failed: {e}")
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {str(e)}")

# def convert_mp3_to_pcm(mp3_data: bytes, sample_rate: int, request_id: str) -> bytes:
#     """
#     Convert MP3 audio to raw PCM format required by Vapi
    
#     Args:
#         mp3_data: MP3 audio bytes
#         sample_rate: Target sample rate (e.g., 24000)
#         request_id: Request ID for logging
        
#     Returns:
#         Raw PCM audio bytes (16-bit, mono, little-endian)
#     """
#     try:
#         logger.info(f"[{request_id}] Converting MP3 to PCM at {sample_rate}Hz")
        
#         # Load MP3 from bytes
#         audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))
        
#         # Convert to target sample rate and mono
#         audio = audio.set_frame_rate(sample_rate)
#         audio = audio.set_channels(1)  # Mono
#         audio = audio.set_sample_width(2)  # 16-bit
        
#         # Export as raw PCM
#         pcm_io = io.BytesIO()
#         audio.export(pcm_io, format="s16le")  # signed 16-bit little-endian
#         pcm_data = pcm_io.getvalue()
        
#         logger.info(f"[{request_id}] Converted to {len(pcm_data)} bytes of PCM")
        
#         return pcm_data
        
#     except Exception as e:
#         logger.error(f"[{request_id}] Audio conversion failed: {e}")
#         raise HTTPException(status_code=500, detail=f"Audio conversion failed: {str(e)}")


@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "service": "Chirp 3 HD TTS for Vapi",
        "version": "1.0.0",
        "status": "operational",
        "provider": "Google Cloud Text-to-Speech",
        "voice": f"{DEFAULT_LANGUAGE}-Chirp3-HD-{DEFAULT_VOICE}"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Verify TTS client is working
        voices = tts_client.list_voices(language_code="en-US")
        
        return {
            "status": "healthy",
            "service": "Chirp 3 HD TTS Bridge",
            "timestamp": datetime.utcnow().isoformat(),
            "google_cloud": "connected",
            "available_voices": len(voices.voices)
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")


@app.post("/api/synthesize")
async def synthesize_speech(
    request: Request,
    authorization: str = Header(None)
):
    """
    Main TTS endpoint for Vapi
    
    Accepts Vapi's voice-request format and returns raw PCM audio
    """
    request_id = str(uuid.uuid4())[:8]
    start_time = datetime.now()
    
    # Verify authentication
    verify_vapi_auth(authorization)
    
    try:
        # Parse request body
        body = await request.json()
        message = body.get('message', {})
        
        # Validate request type
        if message.get('type') != 'voice-request':
            raise HTTPException(status_code=400, detail="Invalid message type")
        
        # Extract parameters
        text = message.get('text', '')
        sample_rate = message.get('sampleRate', 24000)
        
        if not text or not text.strip():
            raise HTTPException(status_code=400, detail="Missing or empty text")
        
        logger.info(f"[{request_id}] TTS request: text_len={len(text)}, rate={sample_rate}Hz")
        
        # Get LINEAR16 PCM directly from Chirp 3 HD (no conversion needed!)
        pcm_audio = synthesize_with_chirp3(
            text=text,
            sample_rate=sample_rate,  # Pass sample rate to Chirp
            language_code=DEFAULT_LANGUAGE,
            voice_name=DEFAULT_VOICE,
            request_id=request_id
        )
        
        # Log completion
        duration = (datetime.now() - start_time).total_seconds() * 1000
        logger.info(f"[{request_id}] ✅ Completed in {duration:.0f}ms, {len(pcm_audio)} bytes")
        
        # Return raw PCM audio
        return Response(
            content=pcm_audio,
            media_type="application/octet-stream",
            headers={
                "Content-Length": str(len(pcm_audio))
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        duration = (datetime.now() - start_time).total_seconds() * 1000
        logger.error(f"[{request_id}] ❌ Failed after {duration:.0f}ms: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": "TTS synthesis failed", "requestId": request_id}
        )
@app.get("/voices")
async def list_voices(language: str = "en-US"):
    """
    List available Chirp 3 HD voices for a language
    """
    try:
        # Get all voices for the language
        response = tts_client.list_voices(language_code=language)
        
        # Filter for Chirp 3 HD voices only
        chirp_voices = [
            {
                "name": voice.name,
                "language": voice.language_codes[0] if voice.language_codes else None,
                "gender": texttospeech.SsmlVoiceGender(voice.ssml_gender).name
            }
            for voice in response.voices
            if "Chirp3-HD" in voice.name
        ]
        
        return {
            "language": language,
            "count": len(chirp_voices),
            "voices": chirp_voices
        }
        
    except Exception as e:
        logger.error(f"Failed to list voices: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    
    logger.info(f"🚀 Starting Chirp 3 HD TTS server on port {port}")
    logger.info(f"📡 Endpoint: http://localhost:{port}/api/synthesize")
    logger.info(f"🏥 Health check: http://localhost:{port}/health")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )