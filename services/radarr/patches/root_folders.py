"""Radarr root folders patch — ensures /data/media/movies exists.

https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
"""

from __future__ import annotations

from ...base import Patch
from ..service import RadarrService

DEFAULT_ROOT_FOLDERS = ["/data/media/movies"]


class SetRootFolders(Patch):
    key = "root_folders"
    name = "Root Folders"
    description = "Paths where movies are stored"
    target = RadarrService
    mandatory = True

    def get_folders(self):
        return self.client.get("/api/v3/rootfolder").json()

    def is_applied(self) -> bool:
        folders = self.get_folders()
        existing = {f["path"] for f in folders} if folders else set()
        return all(p in existing for p in DEFAULT_ROOT_FOLDERS)

    def apply(self) -> None:
        existing = self.get_folders()
        existing_paths = {f["path"] for f in existing} if existing else set()
        for path in DEFAULT_ROOT_FOLDERS:
            if path not in existing_paths:
                self.client.post("/api/v3/rootfolder", json={"path": path})
