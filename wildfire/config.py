"""Central environment and filesystem configuration."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    project_root: Path = PROJECT_ROOT
    database_url: str | None = os.getenv("DATABASE_URL") or None
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

    @property
    def raw_data_dir(self) -> Path:
        return self.project_root / "data" / "raw"

    @property
    def processed_data_dir(self) -> Path:
        return self.project_root / "data" / "processed"

    @property
    def reports_dir(self) -> Path:
        return self.project_root / "data" / "reports"

    @property
    def models_dir(self) -> Path:
        return self.project_root / "models"


settings = Settings()
