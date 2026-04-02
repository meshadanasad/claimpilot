import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    GEMINI_RPM_LIMIT: int = int(os.getenv("GEMINI_RPM_LIMIT", "15"))
    PDF_RENDER_DPI: int = int(os.getenv("PDF_RENDER_DPI", "200"))
    MAX_PDF_SIZE_MB: int = 50


settings = Settings()
