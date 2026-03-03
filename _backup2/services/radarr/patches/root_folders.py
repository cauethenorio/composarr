"""Radarr root folders patch."""

from __future__ import annotations

from ...base import BaseSetRootFolders


class SetRootFolders(BaseSetRootFolders):
    description = "Paths where movies are stored"
    default = ["/data/movies"]
