"""Prowlarr authentication patch."""

from __future__ import annotations

from ...base import BaseSetAuth


class SetAuth(BaseSetAuth):
    api_version = "v1"
