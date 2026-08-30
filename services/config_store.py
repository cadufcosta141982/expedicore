import json
from pathlib import Path

from services.paths import get_data_dir, get_default_logo_path

DATA_DIR = get_data_dir()
CONFIG_FILE = DATA_DIR / "config.json"
DATABASE_FILE = DATA_DIR / "produtos.json"

UNIDADES = ["CX", "UND", "PT", "L", "KG"]
AUTHOR = "Carlos Eduardo"


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def get_effective_logo_path(config: dict) -> str:
    logo = config.get("logo_path", "").strip()
    if logo and Path(logo).exists():
        return logo
    return get_default_logo_path()


def load_config() -> dict:
    ensure_data_dir()
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, encoding="utf-8") as f:
            config = json.load(f)
    else:
        config = {"unidade": "UND", "logo_path": ""}

    if not config.get("logo_path"):
        default_logo = get_default_logo_path()
        if default_logo:
            config["logo_path"] = default_logo

    return config


def save_config(config: dict) -> None:
    ensure_data_dir()
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def load_database() -> list[dict]:
    ensure_data_dir()
    if DATABASE_FILE.exists():
        with open(DATABASE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return []


def save_database(produtos: list[dict]) -> None:
    ensure_data_dir()
    with open(DATABASE_FILE, "w", encoding="utf-8") as f:
        json.dump(produtos, f, ensure_ascii=False, indent=2)


def clear_database() -> None:
    save_database([])
