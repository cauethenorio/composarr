"""Sonarr root folders patch."""

from __future__ import annotations

from ...base import BaseSetRootFolders


class SetRootFolders(BaseSetRootFolders):
    description = "Paths where TV shows are stored"
    default = ["/data/tv"]
