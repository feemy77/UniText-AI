from abc import ABC, abstractmethod

class BaseAIProvider(ABC):
    def __init__(self, api_key: str):
        self.api_key = api_key
        
    @abstractmethod
    async def generate_text(self, prompt: str, context: str = "") -> str:
        pass