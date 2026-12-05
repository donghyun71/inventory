"""환경변수 → .env 파일 순서로 설정값을 읽는다."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = Path(os.environ.get("TOOLKIT_DB", DATA_DIR / "toolkit.db"))


def _load_dotenv() -> None:
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def get(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def require(*names: str) -> None:
    missing = [n for n in names if not get(n)]
    if missing:
        raise ConfigError(f"설정이 필요해요: {', '.join(missing)} (.env 또는 Secrets에 입력)")


class ConfigError(RuntimeError):
    pass
