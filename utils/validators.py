import os
from config.settings import settings

def is_valid_file_type(filename: str) -> bool:
    if not filename: return False
    return os.path.splitext(filename)[1].lower() in settings.SUPPORTED_DOCUMENT_TYPES

def validate_api_key(api_key: str) -> bool:
    return bool(api_key and api_key.strip())