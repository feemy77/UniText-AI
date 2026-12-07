import os
import asyncio
from google import genai
from google.genai import types
from services.ai.base_provider import BaseAIProvider

class GeminiProvider(BaseAIProvider):
    def __init__(self, api_key: str, model_name: str = "gemini-3.1-flash-lite"):
        super().__init__(api_key)
        if not api_key:
            raise ValueError("Gemini API Key is required.")
        
        # Naya aur recommended google-genai SDK Client
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = model_name
        
    async def generate_text(self, prompt: str, context: str = "") -> str:
        # Token limit safeguard (120k chars)
        max_chars = 120000
        if context and len(context) > max_chars:
            context = context[:max_chars] + "\n[Note: Document was trimmed to 120k chars for API safety.]"
            
        full_prompt = f"Context Data:\n{context}\n\nTask Instructions:\n{prompt}" if context else prompt
        
        retries = 3
        last_error = None
        for attempt in range(retries):
            try:
                # ✅ FIX: Warning khatam karne ke liye generate_content ki jagah aio.chats use kiya gaya
                chat = self.client.aio.chats.create(
                    model=self.model_name,
                    config=types.GenerateContentConfig(
                        temperature=0.3
                    )
                )
                
                # Chat session ke zariye message send kiya
                response = await chat.send_message(full_prompt)
                
                return response.text.strip()
                
            except Exception as e:
                last_error = e
                if attempt < retries - 1:
                    await asyncio.sleep(2.0 * (attempt + 1))
                else:
                    break
        
        error_msg = str(last_error)
        if self.api_key in error_msg:
            error_msg = error_msg.replace(self.api_key, "[REDACTED]")
        raise RuntimeError(f"Gemini API Request Failed: {error_msg}")