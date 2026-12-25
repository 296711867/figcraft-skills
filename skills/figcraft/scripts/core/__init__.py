# -*- coding: utf-8 -*-
"""FigCraft 2.0 core package."""
from __future__ import annotations

from pathlib import Path

CORE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = CORE_DIR.parent
SKILL_ROOT = SCRIPTS_DIR.parent

__all__ = ["CORE_DIR", "SCRIPTS_DIR", "SKILL_ROOT"]
