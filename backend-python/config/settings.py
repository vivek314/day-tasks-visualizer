import os
from dotenv import load_dotenv
from groq import Groq
from config.logging import logger

# Load environment variables
load_dotenv()
logger.info("Environment variables loaded")


class Settings:
    """Application settings loaded from environment variables."""
    
    def __init__(self):
        self.GROQ_API_KEY = os.getenv("GROQ_API_KEY")
        self.DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "db")
        self.DB_PATH = os.path.join(self.DB_DIR, "database.sqlite")


settings = Settings()

# AI Models configuration
AI_MODELS = {
    "primary": "llama-3.3-70b-versatile",
    "fallback": "qwen-2.5-7b-instruct"
}
logger.info(f"AI Models configured: Primary={AI_MODELS['primary']}, Fallback={AI_MODELS['fallback']}")

# Groq client - lazy initialization
_groq_client = None


def get_groq_client():
    """Get or initialize the Groq client."""
    global _groq_client
    api_key = settings.GROQ_API_KEY
    
    if _groq_client is None:
        if api_key:
            logger.info(f"GROQ_API_KEY found (length: {len(api_key)}, starts with: {api_key[:10]}...)")
            try:
                logger.info("Initializing Groq client...")
                _groq_client = Groq(api_key=api_key)
                logger.info("✅ Groq client initialized successfully")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Groq client: {type(e).__name__}: {e}")
                return None
        else:
            logger.warning("⚠️ GROQ_API_KEY not found in environment variables")
            return None
    else:
        logger.debug("Using existing Groq client instance")
    
    return _groq_client
