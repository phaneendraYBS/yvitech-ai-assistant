from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    gemini_api_key: str
    knowledge_base_path: str = "data/YVITECH_Chatbot_Knowledge_Base_Complete.md"
    qdrant_db_dir: str = "data/qdrant_db"
    embedding_model: str = "models/gemini-embedding-001"
    chat_model: str = "gemini-3.5-flash-lite"

    class Config:
        env_file = ".env"

settings = Settings()
