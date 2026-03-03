"""Sonarr root folders patch — ensures /data/media/tv exists.

https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
"""

from __future__ import annotations

from ...base import Patch
from ..service import SonarrService

DEFAULT_ROOT_FOLDERS = ["/data/media/tv"]


class SetRootFolders(Patch):
    key = "root_folders"
    name = "Root Folders"
    description = "Paths where TV shows are stored"
    target = SonarrService
    mandatory = True

    def is_applied(self) -> bool:
        folders = self.client.get("/api/v3/rootfolder").json()
        existing_paths = {f["path"] for f in folders} if folders else set()
        return all(p in existing_paths for p in DEFAULT_ROOT_FOLDERS)

    def apply(self) -> None:
        existing = self.client.get("/api/v3/rootfolder").json()
        existing_paths = {f["path"] for f in existing} if existing else set()
        for path in DEFAULT_ROOT_FOLDERS:
            if path not in existing_paths:
                self.client.post("/api/v3/rootfolder", json={"path": path})
