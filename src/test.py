import requests
import os
from dotenv import load_dotenv
from pydub import AudioSegment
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