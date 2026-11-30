"""Where the active profile lives.

Every personal file (preferences, answers, experience, master resumes, outputs, tracker)
lives in one profile folder, so the code never hard-codes a person.

Lookup order:
  1. $JOBAGENT_PROFILE (absolute, or relative to the repo root)
  2. profile/me/        - your own data (git-ignored)
  3. profile/example/   - the fictional demo candidate shipped with the repo
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def profile_dir() -> Path:
    env = os.environ.get("JOBAGENT_PROFILE")
    if env:
        p = Path(env)
        return p if p.is_absolute() else ROOT / p
    me = ROOT / "profile" / "me"
    if (me / "preferences.yaml").exists():
        return me
    return ROOT / "profile" / "example"


def profile_path(*parts: str) -> Path:
    return profile_dir().joinpath(*parts)


def load_preferences() -> dict:
    return yaml.safe_load(profile_path("preferences.yaml").read_text(encoding="utf-8")) or {}


@lru_cache(maxsize=None)
def load_tool_config(name: str) -> dict:
    """Tool settings shared by everyone, e.g. config/linkedin.yaml."""
    return yaml.safe_load((ROOT / "config" / f"{name}.yaml").read_text(encoding="utf-8")) or {}
