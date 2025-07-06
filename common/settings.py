
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class BotSettings(BaseSettings):
    bot_token: str = Field(alias='BOT_TOKEN')

class PostgresSettings(BaseSettings):
    postgres_db: str = Field(alias='POSTGRES_DB', default='postgres') 
    postgres_user: str = Field(alias='POSTGRES_USER', default='postgres')  
    postgres_password: str = Field(alias='POSTGRES_PASSWORD', default='admin') 
    postgres_host: str = Field(alias='POSTGRES_HOST', default='localhost')
    postgres_port: int = Field(alias='POSTGRES_PORT', default=5432)
    
class RedisSettings(BaseSettings):
    redis_host: str = Field(alias='REDIS_HOST', default='localhost')
    redis_port: int = Field(alias='REDIS_PORT', default=6379)
    redis_db: int = Field(alias='REDIS_DB', default=0)

class Settings( BotSettings, PostgresSettings, RedisSettings ):
    jwt_secret: str = Field(alias='JWT_SECRET_KEY', default='supersecret')
    
    binance_group_id: int = Field(alias='BINANCE_GROUP_ID')
    bingx_group_id: int = Field(alias='BINGX_GROUP_ID')
    bitget_group_id: int = Field(alias='BITGET_GROUP_ID')

settings = Settings()