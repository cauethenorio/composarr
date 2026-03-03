from .auth import SetAuth
from .download_client import SetDownloadClient
from .media_management import SetMediaManagement
from .root_folders import SetRootFolders

ALL_PATCHES = [
    SetAuth,
    SetRootFolders,
    SetDownloadClient,
    SetMediaManagement,
]

__all__ = ["ALL_PATCHES"]
