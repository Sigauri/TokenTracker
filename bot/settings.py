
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
    

class Settings( BotSettings, PostgresSettings ):
    jwt_secret: str = Field(alias='JWT_SECRET_KEY', default='supersecret')


settings = Settings()