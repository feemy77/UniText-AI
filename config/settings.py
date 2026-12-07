import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME = "DocSmart AI" 
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    SUPPORTED_DOCUMENT_TYPES = [".txt", ".pdf", ".docx"]

settings = Settings()