"""Sonarr root folders patch — ensures /data/media/tv exists.

https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
"""

from __future__ import annotations

from ...base import Patch
from ..service import SonarrService


class SetRootFolders(Patch):
    key = "root_folders"
    name = "Root Folders"
    description = "Add root folder for TV shows"
    target_class = SonarrService
    mandatory = True

    # auto-injected by caller
    target: SonarrService

    def is_applied(self) -> bool:
        folders = self.target.client.get("/api/v3/rootfolder").json()
        return any([f for f in folders if f["path"] == self.target.root_folder])

    def apply(self) -> None:
        if self.is_applied():
            return

        (self.env.media_dir / "media/tv").mkdir(parents=True, exist_ok=True)

        self.target.client.post(
            "/api/v3/rootfolder", json={"path": self.target.root_folder}
        ).raise_for_status()
