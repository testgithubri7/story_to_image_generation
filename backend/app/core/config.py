from __future__ import annotations

from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Always resolve env from backend root regardless of current working directory.
        env_file=(str(BACKEND_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Pitch Visualizer API"
    app_version: str = "1.0.0"
    # Gemini credentials (kept optional at startup; endpoints handle missing key gracefully).
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_text_model: str = "gemini-1.5-flash"

    # Stable Diffusion (Hugging Face Inference API)
    # Accept both names to match common tutorials and existing local envs.
    hf_api_key: str = Field(default="", validation_alias=AliasChoices("HF_API_KEY", "HUGGINGFACE_API_KEY"))
    hf_sd_model: str = "stabilityai/stable-diffusion-2"
    # Stability AI fallback (optional).
    stability_api_key: str = Field(default="", alias="STABILITY_API_KEY")
    stability_model: str = "sd3.5-large"

    image_size: str = "1024x1024"
    max_scenes: int = 8
    frontend_origin: str = "http://localhost:3000"


settings = Settings()
