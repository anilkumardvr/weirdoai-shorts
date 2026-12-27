"""Load config/brand.yaml (the single source of the channel's branding)."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load(path=None):
    return yaml.safe_load(Path(path or ROOT / 'config/brand.yaml').read_text(encoding='utf-8'))
