"""Application configuration using pydantic-settings"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All secrets should be provided via .env file.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Bot Configuration
    bot_token: str
    admin_ids: str  # Comma-separated Telegram IDs
    
    # Database
    database_url: str  # postgresql+asyncpg://user:pass@host:port/db
    
    # Payment Provider (lava.top)
    lava_api_key: str
    lava_api_secret: str
    lava_webhook_secret: str
    
    # Telegram Channel
    private_channel_id: str  # e.g., "-1001234567890" or "@channelname"
    
    # Partner Program
    partner_commission_rate: float = 0.20  # Default 20%
    
    # Media Assets (optional)
    welcome_video_file_id: str = ""
    expiration_reminder_video_file_id: str = ""
    
    @property
    def admin_ids_list(self) -> list[int]:
        """Parse comma-separated admin IDs into list of integers"""
        return [int(id.strip()) for id in self.admin_ids.split(",") if id.strip()]


# Global config instance
config = Settings()

