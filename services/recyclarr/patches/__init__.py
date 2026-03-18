from .config import SyncSonarr, SyncRadarr
from .sync import RunSync

ALL_PATCHES = [SyncSonarr, SyncRadarr, RunSync]

__all__ = ["ALL_PATCHES"]
