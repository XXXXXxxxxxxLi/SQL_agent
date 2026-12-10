from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com/"
    deepseek_model: str = "deepseek-flash"
    db_dsn: str

    # 9.3 新增：HTTP 边界配置。全部外置，代码里不硬编码任何密钥或域名。
    api_access_key: str | None = None               # /ask 的 X-API-Key；None 时 fail-secure
    rate_limit_per_minute: int = 10                 # 单 IP 每分钟允许的请求数
    allowed_origins: str = "http://127.0.0.1:5500,http://localhost:5500"  # CORS 白名单，逗号分隔；localhost 与 127.0.0.1 是两个不同 origin，都要放行


settings = Settings()
