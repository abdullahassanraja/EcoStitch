"""Configuration and Environment Settings for EcoStitch FastAPI Backend."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)
else:
    load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv(
        "SUPABASE_ANON_KEY",
        ""
    )
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # Storage and Table Names
    STORAGE_BUCKET: str = os.getenv("SUPABASE_STORAGE_BUCKET", "garment-images")
    GARMENTS_TABLE: str = os.getenv("SUPABASE_GARMENTS_TABLE", "garments")

    # Server Settings
    PORT: int = int(os.getenv("PORT", "8000"))
    HOST: str = os.getenv("HOST", "127.0.0.1")

    # Gemini AI Settings
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_IMAGE_MODEL: str = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")

    ENABLE_REMOTE_PREVIEW_ANALYSIS: bool = os.getenv("ENABLE_REMOTE_PREVIEW_ANALYSIS", "false").lower() == "true"

    # MockupProvider selection: "gemini" (default) | "qwen" (stub)
    MOCKUP_PROVIDER: str = os.getenv("MOCKUP_PROVIDER", "template")

    def validate_keys(self) -> None:
        """Validates that critical Supabase credentials are configured."""
        if not self.SUPABASE_URL or "your-project" in self.SUPABASE_URL:
            raise ValueError(
                "SUPABASE_URL is missing or using placeholder in .env. Please set a valid project URL."
            )
        if not self.SUPABASE_SERVICE_ROLE_KEY or "your-supabase-service-role-key" in self.SUPABASE_SERVICE_ROLE_KEY:
            # We log a clear warning rather than terminating on import so tests/app can still bootstrap
            print(
                "[WARNING] SUPABASE_SERVICE_ROLE_KEY is not set or using placeholder in .env! "
                "Supabase operations requiring service_role bypass will fail until you provide your secret key in .env."
            )
        if not self.GEMINI_API_KEY:
            print(
                "[WARNING] GEMINI_API_KEY is not set. "
                "AI mockup generation will return {status: 'unavailable'} until configured."
            )


settings = Settings()
# Supabase settings are retained only for reference; local mode requires no cloud keys.
