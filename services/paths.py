import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def get_app_dir() -> Path:
    if is_frozen():
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def get_bundle_dir() -> Path:
    if is_frozen():
        return Path(sys._MEIPASS)
    return get_app_dir()


def get_data_dir() -> Path:
    if is_frozen():
        data = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "RomaneioSeparacao"
        data.mkdir(parents=True, exist_ok=True)
        return data
    data = get_app_dir() / "data"
    data.mkdir(parents=True, exist_ok=True)
    return data


def get_asset_path(filename: str) -> Path:
    return get_bundle_dir() / "assets" / filename


def get_default_logo_path() -> str:
    logo = get_asset_path("codevision_logo.png")
    return str(logo) if logo.exists() else ""
