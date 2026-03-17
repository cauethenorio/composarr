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
        folders = self.target.client.list_items("rootfolder")
        return any(f["path"] == self.target.root_folder for f in folders)

    def apply(self) -> None:
        self.target.client.create_item(
            "rootfolder", {"path": self.target.root_folder}
        ).raise_for_status()
