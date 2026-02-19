import requests
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration from .env
VAPI_API_KEY = os.getenv("VAPI_API_KEY")  
VAPI_CREDENTIAL_ID = os.getenv("CREDENTIAL_ID")  
SERVER_URL = os.getenv("SERVER_URL")  

def create_vapi_assistant():
    """Create Vapi assistant with Chirp 3 HD TTS for Urdu"""
    
    assistant_config = {
        "name": "Chirp 3 HD Urdu Assistant",
        
        "model": {
            "provider": "openai",
            "model": "gpt-4",
            "messages": [
                {
                    "role": "system",
                    "content": """You are a helpful AI assistant that speaks in Urdu/Hindi. 
                    Keep your responses natural and conversational in Urdu.
                    Use simple, clear language.
                    آپ ایک مددگار اے آئی اسسٹنٹ ہیں جو اردو میں بات کرتے ہیں۔"""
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
            "language": "hi"  # Use Hindi for transcription (closest to Urdu)
        },
        
        "firstMessage": "السلام علیکم! میں گوگل کی Chirp 3 HD آواز سے چلتا ہوں۔ میں آپ کی کیسے مدد کر سکتا ہوں؟"
    }
    
    print("Creating Vapi assistant with Chirp 3 HD (Urdu)...\n")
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