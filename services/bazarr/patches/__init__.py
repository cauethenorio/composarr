from .auth import SetAuth
from .connect_radarr import ConnectRadarr
from .connect_sonarr import ConnectSonarr
from .languages import SetLanguages
from .providers import SetProviders
from .subtitle_sync import SetSubtitleSync

ALL_PATCHES = [
    SetAuth,
    ConnectSonarr,
    ConnectRadarr,
    SetLanguages,
    SetProviders,
    SetSubtitleSync,
]

__all__ = ["ALL_PATCHES"]
