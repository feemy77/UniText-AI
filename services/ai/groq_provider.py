from groq import AsyncGroq
from services.ai.base_provider import BaseAIProvider

class GroqProvider(BaseAIProvider):
    def __init__(self, api_key: str, model_name: str = "openai/gpt-oss-20b"):
        super().__init__(api_key)
        if not api_key:
            raise ValueError("Groq API Key is required.")
        
        self.model_name = model_name
        # Timeout 60 seconds set kiya hai taake request timeout ka error na aaye
        self.client = AsyncGroq(api_key=self.api_key, timeout=60.0)
        
    async def generate_text(self, prompt: str, context: str = "") -> str:
        # Full document chunks ke liye limit barha kar 120,000 characters kar di hai
        max_chars = 120000
        if context and len(context) > max_chars:
            context = context[:max_chars] + "\n[Note: Document was trimmed to 120k chars for API safety.]"
            
        full_prompt = f"Context Data:\n{context}\n\nTask Instructions:\n{prompt}" if context else prompt
        
        try:
            chat_completion = await self.client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": full_prompt,
                    }
                ],
                model=self.model_name,
                temperature=0.3,
            )
            return chat_completion.choices[0].message.content
            
        except Exception as e:
            error_msg = str(e)
            if self.api_key in error_msg:
                error_msg = error_msg.replace(self.api_key, "[REDACTED]")
            raise RuntimeError(f"Groq API Request Failed: {error_msg}")