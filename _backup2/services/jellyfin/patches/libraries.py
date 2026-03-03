"""Jellyfin media libraries patch."""

from __future__ import annotations

from ...base import Patch

_LIBRARIES = [
    {"name": "Movies", "collectionType": "movies", "path": "/data/movies"},
    {"name": "TV Shows", "collectionType": "tvshows", "path": "/data/tv"},
]

_LIBRARY_OPTIONS = {
    "EnableRealtimeMonitor": True,
    "EnableChapterImageExtraction": False,
    "ExtractChapterImagesDuringLibraryScan": False,
    "EnableEmbeddedTitles": False,
    "EnableInternetProviders": True,
    "SaveLocalMetadata": False,
    "PreferredMetadataLanguage": "en",
    "MetadataCountryCode": "US",
}


class SetLibraries(Patch[bool]):
    """Create Movies and TV Shows libraries at the correct paths."""

    key = "libraries"
    name = "Media Libraries"
    description = "Create Movies and TV Shows libraries for Jellyfin"
    type = "bool"
    default = True
    hidden = True
    guide_url = "https://jellyfin.org/docs/general/server/libraries/"

    @property
    def current(self) -> bool:
        try:
            resp = self.client.get("/Library/VirtualFolders")
            if resp.status_code == 200:
                existing = {f["Name"] for f in resp.json()}
                return all(lib["name"] in existing for lib in _LIBRARIES)
        except Exception:
            pass
        return False

    def push(self) -> None:
        try:
            resp = self.client.get("/Library/VirtualFolders")
            existing = {f["Name"] for f in resp.json()} if resp.status_code == 200 else set()
        except Exception:
            existing = set()

        for lib in _LIBRARIES:
            if lib["name"] in existing:
                continue

            self.client.post(
                "/Library/VirtualFolders",
                params={
                    "name": lib["name"],
                    "collectionType": lib["collectionType"],
                    "refreshLibrary": "false",
                },
                json={
                    "LibraryOptions": _LIBRARY_OPTIONS,
                    "PathInfos": [{"Path": lib["path"]}],
                },
            )
