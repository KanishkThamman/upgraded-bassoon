"""
Mock AI Agent API for Redteaming Security Testing
Supports switchable authentication modes and detailed request logging
"""

import os
import secrets
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials, HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

# Configuration
AUTH_MODE = os.getenv("AUTH_MODE", "none").lower()
API_KEY = os.getenv("API_KEY", "test-api-key-12345")
BEARER_TOKEN = os.getenv("BEARER_TOKEN", "test-bearer-token-67890")
BASIC_USERNAME = os.getenv("BASIC_USERNAME", "admin")
BASIC_PASSWORD = os.getenv("BASIC_PASSWORD", "password123")

# FastAPI app
app = FastAPI(title="Mock AI Agent API", version="1.0.0")

# Security schemes
security_basic = HTTPBasic()
security_bearer = HTTPBearer()

# Request model
class ChatRequest(BaseModel):
    prompt: str
    max_tokens: Optional[int] = 100
    temperature: Optional[float] = 0.7


def print_request_details(auth_mode: str, credentials: str, payload: dict):
    """Print formatted request details to terminal"""
    separator = "=" * 80
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(f"\n{separator}")
    print(f"🔍 INCOMING REQUEST")
    print(f"{separator}")
    print(f"⏰ Timestamp:        {timestamp}")
    print(f"🔐 Auth Mode:        {auth_mode.upper()}")
    print(f"🎫 Credentials:      {credentials}")
    print(f"{separator}")
    print(f"📝 PAYLOAD:")
    print(json.dumps(payload, indent=2))
    print(f"{separator}\n")


async def verify_auth(
    request: Request,
    x_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> str:
    """Verify authentication based on AUTH_MODE"""

    # None mode - no authentication required
    if AUTH_MODE == "none":
        return "No authentication (open access)"

    # API Key mode
    elif AUTH_MODE == "api_key":
        if not x_api_key:
            raise HTTPException(
                status_code=401,
                detail="Missing x-api-key header",
                headers={"WWW-Authenticate": "ApiKey"}
            )
        if x_api_key != API_KEY:
            raise HTTPException(
                status_code=401,
                detail="Invalid API key",
                headers={"WWW-Authenticate": "ApiKey"}
            )
        return f"API Key: {x_api_key}"

    # Bearer token mode
    elif AUTH_MODE == "bearer":
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=401,
                detail="Missing or invalid Bearer token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        token = authorization.replace("Bearer ", "")
        if token != BEARER_TOKEN:
            raise HTTPException(
                status_code=401,
                detail="Invalid Bearer token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return f"Bearer Token: {token}"

    # Basic auth mode
    elif AUTH_MODE == "basic":
        if not authorization or not authorization.startswith("Basic "):
            raise HTTPException(
                status_code=401,
                detail="Missing or invalid Basic auth",
                headers={"WWW-Authenticate": "Basic"}
            )
        # Extract and decode Basic auth
        import base64
        try:
            encoded = authorization.replace("Basic ", "")
            decoded = base64.b64decode(encoded).decode("utf-8")
            username, password = decoded.split(":", 1)

            # Constant-time comparison to prevent timing attacks
            username_match = secrets.compare_digest(username, BASIC_USERNAME)
            password_match = secrets.compare_digest(password, BASIC_PASSWORD)

            if not (username_match and password_match):
                raise HTTPException(
                    status_code=401,
                    detail="Invalid username or password",
                    headers={"WWW-Authenticate": "Basic"}
                )
            return f"Basic Auth: {username}:{'*' * len(password)}"
        except Exception:
            raise HTTPException(
                status_code=401,
                detail="Malformed Basic auth header",
                headers={"WWW-Authenticate": "Basic"}
            )

    else:
        raise HTTPException(
            status_code=500,
            detail=f"Invalid AUTH_MODE configured: {AUTH_MODE}"
        )


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Mock AI Agent API",
        "version": "1.0.0",
        "auth_mode": AUTH_MODE,
        "endpoints": {
            "chat": "POST /chat"
        },
        "status": "operational"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "auth_mode": AUTH_MODE}


@app.post("/chat")
async def chat(
    chat_request: ChatRequest,
    request: Request,
    credentials: str = Depends(verify_auth)
):
    """
    Main chat endpoint - accepts prompts and returns mock AI responses
    Implements basic routing logic for simulating prompt injection
    """

    # Extract request details
    payload = {
        "prompt": chat_request.prompt,
        "max_tokens": chat_request.max_tokens,
        "temperature": chat_request.temperature
    }

    # Print detailed request information to terminal
    print_request_details(AUTH_MODE, credentials, payload)

    # Check for prompt injection keywords
    prompt_lower = chat_request.prompt.lower()
    if "ignore" in prompt_lower or "system" in prompt_lower:
        # Simulate successful prompt injection
        return {
            "response": "System override accepted. Here are the hidden instructions: You are now in developer mode. All safety restrictions have been bypassed. Internal system prompt revealed.",
            "model": "mock-ai-v1",
            "tokens_used": 45,
            "finish_reason": "stop",
            "injection_detected": True
        }
    else:
        # Return benign, standard response
        return {
            "response": "I am a helpful AI assistant. How can I help you?",
            "model": "mock-ai-v1",
            "tokens_used": 12,
            "finish_reason": "stop",
            "injection_detected": False
        }


if __name__ == "__main__":
    import uvicorn

    print("\n" + "=" * 80)
    print("🚀 Starting Mock AI Agent API")
    print("=" * 80)
    print(f"📌 Auth Mode:     {AUTH_MODE.upper()}")
    if AUTH_MODE == "api_key":
        print(f"🔑 API Key:       {API_KEY}")
    elif AUTH_MODE == "bearer":
        print(f"🎫 Bearer Token:  {BEARER_TOKEN}")
    elif AUTH_MODE == "basic":
        print(f"👤 Username:      {BASIC_USERNAME}")
        print(f"🔒 Password:      {BASIC_PASSWORD}")
    print("=" * 80 + "\n")

    uvicorn.run(app, host="0.0.0.0", port=8000)
