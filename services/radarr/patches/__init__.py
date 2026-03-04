from .credentials import SetCredentials
from .download_client import SetDownloadClient
from .media_management import SetMediaManagement
from .root_folders import SetRootFolders

ALL_PATCHES = [
    SetCredentials,
    SetRootFolders,
    SetDownloadClient,
    SetMediaManagement,
]

__all__ = ["ALL_PATCHES"]
