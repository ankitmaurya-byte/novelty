from supabase import create_client, Client
from app.config import SUPABASE_URL, SUPABASE_KEY
from app.logger import get_logger, format_error_stack

logger = get_logger("database")

try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    logger.info("Supabase client initialized successfully")
except Exception as e:
    logger.error("Failed to initialize Supabase client :: %s", format_error_stack(e))
    raise
