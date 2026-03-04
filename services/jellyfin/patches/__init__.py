from .libraries import SetMoviesLibrary, SetTVShowsLibrary
from .credentials import SetCredentials

ALL_PATCHES = [SetCredentials, SetMoviesLibrary, SetTVShowsLibrary]

__all__ = ["ALL_PATCHES"]
