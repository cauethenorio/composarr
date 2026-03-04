"""Radarr root folders patch — ensures /data/media/movies exists.

https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
"""

from __future__ import annotations

from ...base import Patch
from ..service import RadarrService


class SetRootFolders(Patch):
    key = "root_folders"
    name = "Root Folders"
    description = "Add root folder for movies"
    target_class = RadarrService
    mandatory = True

    # auto-injected by caller
    target: RadarrService

    def is_applied(self) -> bool:
        folders = self.target.client.get("/api/v3/rootfolder").json()
        return any([f for f in folders if f["path"] == self.target.root_folder])

    def apply(self) -> None:
        if self.is_applied():
            return

        (self.env.media_dir / "media/movies").mkdir(parents=True, exist_ok=True)

        self.target.client.post(
            "/api/v3/rootfolder", json={"path": self.target.root_folder}
        ).raise_for_status()
