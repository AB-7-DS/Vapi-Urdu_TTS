# Complete Guide: Chirp 3 HD TTS + Vapi Integration (Python + FastAPI)

This guide shows you how to integrate Google Cloud's Chirp 3 HD voices with Vapi using Python and FastAPI.

## What is Chirp 3 HD?

- **Provider**: Google Cloud Text-to-Speech
- **Quality**: High-fidelity, natural-sounding speech with human-like intonation
- **Languages**: 31 languages supported
- **Voices**: 8 distinct voice options (4 male, 4 female)
- **Audio Format**: MP3, LINEAR16, OGG_OPUS, etc.

---

## Prerequisites

- ✅ Google Cloud Platform account
- ✅ Vapi account
- ✅ Python 3.8+
- ✅ Basic understanding of FastAPI

---

## Part 1: Google Cloud Setup

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **"Select a project"** → **"New Project"**
3. Name it: `vapi-chirp-tts`
4. Click **"Create"**

### Step 2: Enable Text-to-Speech API

1. In your project, go to **APIs & Services** → **Library**
2. Search for **"Cloud Text-to-Speech API"**
3. Click **"Enable"**

### Step 3: Create Service Account & Download Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **"Create Credentials"** → **"Service Account"**
3. Name: `vapi-tts-service`
4. Grant role: **"Cloud Text-to-Speech API User"**
5. Click **"Done"**
6. Click on the created service account
7. Go to **"Keys"** tab
8. Click **"Add Key"** → **"Create New Key"**
9. Select **JSON** format
10. Download the file (save as `google-credentials.json`)

---

## Part 2: Project Setup

### Step 1: Create Project Directory

```bash
mkdir chirp-vapi-tts
cd chirp-vapi-tts
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install fastapi uvicorn python-dotenv google-cloud-texttospeech pydub
```

### Step 4: Create Project Structure

```
chirp-vapi-tts/
├── .env
├── .gitignore
├── google-credentials.json
├── server.py
├── test_server.py
├── create_assistant.py
└── requirements.txt
```

---

## Part 3: Create the FastAPI Server

### Create `.env` file:

```env
# Google Cloud credentials path
GOOGLE_APPLICATION_CREDENTIALS=./google-credentials.json

# Your Google Cloud Project ID
GOOGLE_CLOUD_PROJECT_ID=vapi-chirp-tts

# Security token for Vapi authentication
VAPI_SECRET=your_secure_random_secret_here

# Server configuration
PORT=8000
```

### Create `requirements.txt`:

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-dotenv==1.0.0
google-cloud-texttospeech==2.16.0
pydub==0.25.1
```

### Create `.gitignore`:

```
.env
google-credentials.json
venv/
__pycache__/
*.pyc
*.pcm
*.mp3
```

### Create `server.py`:

```python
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
    language_code: str = DEFAULT_LANGUAGE,
    voice_name: str = DEFAULT_VOICE,
    request_id: str = None
) -> bytes:
    """
    Synthesize speech using Chirp 3 HD voices
    
    Args:
        text: Text to synthesize
        language_code: Language code (e.g., 'en-US')
        voice_name: Voice name (e.g., 'Aoede')
        request_id: Request ID for logging
        
    Returns:
        MP3 audio bytes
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
        
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            # Optional: adjust speaking rate and pitch
            # speaking_rate=1.0,  # Range: 0.25 to 4.0
            # pitch=0.0,          # Range: -20.0 to 20.0
        )
        
        # Perform the synthesis
        response = tts_client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config
        )
        
        logger.info(f"[{request_id}] Chirp 3 responded with {len(response.audio_content)} bytes")
        
        return response.audio_content
        
    except Exception as e:
        logger.error(f"[{request_id}] Chirp 3 synthesis failed: {e}")
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {str(e)}")


def convert_mp3_to_pcm(mp3_data: bytes, sample_rate: int, request_id: str) -> bytes:
    """
    Convert MP3 audio to raw PCM format required by Vapi
    
    Args:
        mp3_data: MP3 audio bytes
        sample_rate: Target sample rate (e.g., 24000)
        request_id: Request ID for logging
        
    Returns:
        Raw PCM audio bytes (16-bit, mono, little-endian)
    """
    try:
        logger.info(f"[{request_id}] Converting MP3 to PCM at {sample_rate}Hz")
        
        # Load MP3 from bytes
        audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))
        
        # Convert to target sample rate and mono
        audio = audio.set_frame_rate(sample_rate)
        audio = audio.set_channels(1)  # Mono
        audio = audio.set_sample_width(2)  # 16-bit
        
        # Export as raw PCM
        pcm_io = io.BytesIO()
        audio.export(pcm_io, format="s16le")  # signed 16-bit little-endian
        pcm_data = pcm_io.getvalue()
        
        logger.info(f"[{request_id}] Converted to {len(pcm_data)} bytes of PCM")
        
        return pcm_data
        
    except Exception as e:
        logger.error(f"[{request_id}] Audio conversion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Audio conversion failed: {str(e)}")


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
        
        # Synthesize with Chirp 3 HD
        mp3_audio = synthesize_with_chirp3(
            text=text,
            language_code=DEFAULT_LANGUAGE,
            voice_name=DEFAULT_VOICE,
            request_id=request_id
        )
        
        # Convert to PCM format for Vapi
        pcm_audio = convert_mp3_to_pcm(mp3_audio, sample_rate, request_id)
        
        # Log completion
        duration = (datetime.now() - start_time).total_seconds() * 1000
        logger.info(f"[{request_id}] Completed in {duration:.0f}ms, {len(pcm_audio)} bytes")
        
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
        logger.error(f"[{request_id}] Failed after {duration:.0f}ms: {e}")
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
```

---

## Part 4: Testing Your Server

### Create `test_server.py`:

```python
import requests
import os
from dotenv import load_dotenv

load_dotenv()

VAPI_SECRET = os.getenv('VAPI_SECRET')
BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("🏥 Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    
    if response.status_code == 200:
        print("✅ Health check passed")
        print(f"   Response: {response.json()}")
    else:
        print(f"❌ Health check failed: {response.status_code}")
    print()

def test_voices():
    """Test voices listing"""
    print("🎤 Testing voices endpoint...")
    response = requests.get(f"{BASE_URL}/voices?language=en-US")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {data['count']} Chirp 3 HD voices")
        for voice in data['voices'][:3]:  # Show first 3
            print(f"   - {voice['name']}")
    else:
        print(f"❌ Failed: {response.status_code}")
    print()

def test_synthesize():
    """Test TTS synthesis"""
    print("🔊 Testing TTS synthesis...")
    
    payload = {
        "message": {
            "type": "voice-request",
            "text": "Hello! This is a test of Chirp 3 HD voices. The quality is amazing!",
            "sampleRate": 24000,
            "timestamp": 1234567890
        }
    }
    
    headers = {
        "Authorization": f"Bearer {VAPI_SECRET}",
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        f"{BASE_URL}/api/synthesize",
        json=payload,
        headers=headers
    )
    
    if response.status_code == 200:
        print("✅ Synthesis successful")
        print(f"   Audio size: {len(response.content)} bytes")
        
        # Save to file
        with open("test-chirp-output.pcm", "wb") as f:
            f.write(response.content)
        print("   Saved to: test-chirp-output.pcm")
    else:
        print(f"❌ Synthesis failed: {response.status_code}")
        print(f"   Error: {response.text}")
    print()

def test_authentication():
    """Test authentication"""
    print("🔐 Testing authentication...")
    
    # Test without auth
    response = requests.post(f"{BASE_URL}/api/synthesize", json={})
    if response.status_code == 401:
        print("✅ Correctly rejects unauthenticated requests")
    else:
        print(f"❌ Expected 401, got {response.status_code}")
    print()

if __name__ == "__main__":
    print("=" * 60)
    print("Chirp 3 HD TTS Server Tests")
    print("=" * 60)
    print()
    
    test_health()
    test_voices()
    test_authentication()
    test_synthesize()
    
    print("=" * 60)
    print("Tests complete!")
    print("=" * 60)
```

### Run the tests:

```bash
# Terminal 1: Start the server
python server.py

# Terminal 2: Run tests
python test_server.py
```

---

## Part 5: Configure Vapi Assistant

### Create `create_assistant.py`:

```python
import requests
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
VAPI_API_KEY = "your-vapi-api-key"  # Get from Vapi Dashboard
VAPI_CREDENTIAL_ID = "your-credential-id"  # From Vapi Dashboard
SERVER_URL = "https://your-server-url.com/api/synthesize"  # Your deployed URL

def create_vapi_assistant():
    """Create Vapi assistant with Chirp 3 HD TTS"""
    
    assistant_config = {
        "name": "Chirp 3 HD Assistant",
        
        "model": {
            "provider": "openai",
            "model": "gpt-4",
            "messages": [
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant with a natural, conversational voice."
                }
            ],
            "temperature": 0.7
        },
        
        "voice": {
            "provider": "custom-voice",
            "server": {
                "url": SERVER_URL,
                "credentialId": VAPI_CREDENTIAL_ID,
                "timeoutSeconds": 45
            },
            "fallbackPlan": {
                "voices": [
                    {
                        "provider": "11labs",
                        "voiceId": "21m00Tcm4TlvDq8ikWAM"
                    }
                ]
            }
        },
        
        "transcriber": {
            "provider": "deepgram",
            "model": "nova-2",
            "language": "en"
        },
        
        "firstMessage": "Hello! I'm powered by Google's Chirp 3 HD voices. How can I help you today?"
    }
    
    print("Creating Vapi assistant with Chirp 3 HD...\n")
    print(f"Server URL: {SERVER_URL}")
    print(f"Credential ID: {VAPI_CREDENTIAL_ID}\n")
    
    response = requests.post(
        "https://api.vapi.ai/assistant",
        json=assistant_config,
        headers={
            "Authorization": f"Bearer {VAPI_API_KEY}",
            "Content-Type": "application/json"
        }
    )
    
    if response.status_code == 200 or response.status_code == 201:
        data = response.json()
        print("✅ Assistant created successfully!\n")
        print("Assistant Details:")
        print(f"├─ ID: {data['id']}")
        print(f"├─ Name: {data['name']}")
        print(f"├─ Voice Provider: {data['voice']['provider']}")
        print(f"└─ Voice Server: {data['voice']['server']['url']}")
        print(f"\n📋 Save this Assistant ID:")
        print(data['id'])
        
        return data
    else:
        print(f"❌ Failed to create assistant: {response.status_code}")
        print(response.json())
        return None

if __name__ == "__main__":
    create_vapi_assistant()
```

---

## Part 6: Deployment

### Option 1: Deploy to Railway

1. **Install Railway CLI**:
   ```bash
   npm install -g @railway/cli
   ```

2. **Login**:
   ```bash
   railway login
   ```

3. **Initialize project**:
   ```bash
   railway init
   ```

4. **Upload credentials as environment variable**:
   ```bash
   # Get base64 of credentials file
   cat google-credentials.json | base64
   
   # Add to Railway as env var
   railway variables set GOOGLE_CREDENTIALS_BASE64="<paste base64 here>"
   ```

5. **Create `Procfile`**:
   ```
   web: python server.py
   ```

6. **Deploy**:
   ```bash
   railway up
   ```

### Option 2: Deploy to Render

1. Create `render.yaml`:
   ```yaml
   services:
     - type: web
       name: chirp-vapi-tts
       env: python
       buildCommand: pip install -r requirements.txt
       startCommand: python server.py
       envVars:
         - key: GOOGLE_CREDENTIALS_BASE64
           sync: false
         - key: VAPI_SECRET
           generateValue: true
         - key: PORT
           value: 8000
   ```

2. Push to GitHub
3. Connect to Render
4. Add environment variables
5. Deploy

---

## Part 7: Advanced Customization

### Multiple Languages Support

Modify `server.py` to detect language:

```python
def detect_language(text: str) -> str:
    """Simple language detection based on text"""
    # You can use a library like langdetect for better detection
    if any(ord(char) > 0x0600 and ord(char) < 0x06FF for char in text):
        return "ar-XA"  # Arabic
    elif any(ord(char) > 0x0900 and ord(char) < 0x097F for char in text):
        return "hi-IN"  # Hindi
    elif any(ord(char) > 0x0A80 and ord(char) < 0x0AFF for char in text):
        return "gu-IN"  # Gujarati
    else:
        return "en-US"  # Default to English
```

### Voice Selection Based on Context

```python
def select_voice_by_mood(text: str, gender_preference: str = "female") -> str:
    """Select voice based on text mood and gender preference"""
    # Female voices: Aoede, Kore, Leda, Fenrir
    # Male voices: Puck, Charon, Orus, Zephyr
    
    if gender_preference == "female":
        # Aoede: Professional, clear
        # Kore: Warm, friendly
        # Leda: Energetic, young
        # Fenrir: Calm, soothing
        return "Aoede"
    else:
        # Puck: Professional, authoritative
        # Charon: Deep, confident
        # Orus: Friendly, conversational
        # Zephyr: Calm, reassuring
        return "Puck"
```

### Add SSML Support

```python
from google.cloud import texttospeech

def synthesize_with_ssml(ssml_text: str, language_code: str, voice_name: str):
    """Synthesize using SSML for advanced control"""
    
    synthesis_input = texttospeech.SynthesisInput(ssml=ssml_text)
    
    voice = texttospeech.VoiceSelectionParams(
        name=f"{language_code}-Chirp3-HD-{voice_name}",
        language_code=language_code
    )
    
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3,
        speaking_rate=1.0,
        pitch=0.0,
        volume_gain_db=0.0
    )
    
    response = tts_client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config
    )
    
    return response.audio_content
```

---

## Troubleshooting

### Issue: "Google credentials not found"

**Solution:**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/full/path/to/google-credentials.json"
```

### Issue: "Permission denied" error

**Solution:**
Make sure the service account has the "Cloud Text-to-Speech API User" role.

### Issue: "No audio output"

**Solution:**
Check that FFmpeg is installed:
```bash
ffmpeg -version
```

### Issue: "Voice not found"

**Solution:**
List available voices:
```python
python -c "from google.cloud import texttospeech; client = texttospeech.TextToSpeechClient(); print([v.name for v in client.list_voices().voices if 'Chirp3' in v.name])"
```

---

## Supported Languages & Voices

| Language | Code | Voices |
|----------|------|--------|
| English (US) | en-US | All 8 voices |
| English (UK) | en-GB | All 8 voices |
| Spanish | es-ES | All 8 voices |
| French | fr-FR | All 8 voices |
| German | de-DE | All 8 voices |
| Hindi | hi-IN | All 8 voices |
| Arabic | ar-XA | All 8 voices |
| Portuguese (BR) | pt-BR | All 8 voices |
| Japanese | ja-JP | All 8 voices |
| Korean | ko-KR | All 8 voices |
| And 21 more... | | |

**Available Voices:**
1. **Aoede** - Female, professional
2. **Kore** - Female, warm
3. **Leda** - Female, energetic
4. **Fenrir** - Female, calm
5. **Puck** - Male, authoritative
6. **Charon** - Male, deep
7. **Orus** - Male, friendly
8. **Zephyr** - Male, reassuring

---

## Cost Considerations

**Google Cloud Pricing (as of 2025):**
- Chirp 3 HD: ~$16 per million characters
- More expensive than standard voices but much higher quality

**Tips to reduce costs:**
- Cache frequent phrases
- Use streaming for long content
- Monitor usage in Google Cloud Console

---

## Next Steps

✅ You now have a production-ready Chirp 3 HD + Vapi integration!

**Enhancements:**
- Add caching layer (Redis) for common phrases
- Implement rate limiting
- Add monitoring with Prometheus/Grafana
- Create multiple voice profiles
- Add SSML support for advanced voice control
- Implement language auto-detection

---

## Support & Resources

- **Google Cloud TTS Docs**: https://cloud.google.com/text-to-speech/docs
- **Chirp 3 HD Guide**: https://cloud.google.com/text-to-speech/docs/chirp3-hd
- **Vapi Documentation**: https://docs.vapi.ai
- **FastAPI Docs**: https://fastapi.tiangolo.com

---

**Congratulations!** 🎉 You've successfully integrated Google's Chirp 3 HD voices with Vapi!
