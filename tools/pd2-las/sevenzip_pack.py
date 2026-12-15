"""Deterministic `.7z` archives for the distribution packs: write bytes, read members.

Every tracked pack in `dist/` is a `.7z` (LZMA2, preset 9 + extreme) with sorted
names, one fixed timestamp, mode 0644, so a rebuild from the same content is the
same bytes. `sevenzip_bytes(entries)` is the one writer (the packs moved from
`.zip` to `.7z` on 2026-12-15, D154).

`Archive` is the one reader: it opens a `.7z` or a `.zip` by content and offers the
small `ZipFile` surface the tools and the suite use (`namelist`, `infolist`,
`read`, `testzip`). A `.7z` is extracted once, on the first `read`, into memory
(0.3-0.6 s for the audio packs, the whole unpacked tree of the largest pack is
250 MB); a `.zip` is handed to `zipfile` untouched so scratch fixtures keep
working.

A note on reproducibility: the LZMA2 encoder is the interpreter's `lzma` module,
so the bytes depend on the pinned py7zr and on the liblzma that interpreter links.
The same environment rebuilds the tracked bytes exactly (verified across
processes); a different liblzma is a different build environment, like a
different Pillow.
"""
from __future__ import annotations

import calendar
import io
import zipfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import py7zr
from py7zr.exceptions import ArchiveError, Bad7zFile
from py7zr.helpers import ArchiveTimestamp
from py7zr.io import Py7zIO, WriterFactory
from py7zr.properties import FILTER_LZMA2, PRESET_EXTREME
from py7zr.py7zr import FileInfoDict, SevenZipFile

#: the fixed timestamp every tracked archive carries (2020-01-01 00:00:00 UTC)
STAMP: tuple[int, int, int, int, int, int] = (2020, 1, 1, 0, 0, 0)
#: the mode bits of every member (regular file, 0644)
MODE = 0o644
#: archive suffixes the distribution knows: `.7z` now, `.zip` for scratch inputs
SUFFIXES: tuple[str, ...] = (".7z", ".zip")
#: what raises on an unreadable archive of either kind
ARCHIVE_ERRORS = (zipfile.BadZipFile, Bad7zFile, ArchiveError)
#: the one LZMA2 filter the writer uses
FILTERS = [{"id": FILTER_LZMA2, "preset": 9 | PRESET_EXTREME}]


def _timestamp(stamp: tuple[int, ...]) -> ArchiveTimestamp:
    """A fixed Wwise/7z FILETIME for `stamp` (a UTC tuple, seconds precision)."""
    return ArchiveTimestamp((calendar.timegm(tuple(stamp)) + 11644473600) * 10_000_000)


def _writer_class(stamp: tuple[int, ...]) -> type[SevenZipFile]:
    """A `SevenZipFile` whose members carry `stamp`, mode 0644 and 0x20 attributes."""
    when = _timestamp(stamp)
    attributes = 0x20 | 0x8000 | (MODE << 16)

    class _DeterministicSevenZipFile(SevenZipFile):
        @staticmethod
        def _make_file_info_from_name(bio, size, arcname):  # type: ignore[override]
            return FileInfoDict(
                origin=None,
                data=bio,
                filename=Path(arcname).as_posix(),
                uncompressed=size,
                emptystream=False,
                attributes=attributes,
                creationtime=when,
                lastwritetime=when,
                lastaccesstime=when,
            )

    return _DeterministicSevenZipFile


def sevenzip_bytes(entries: Iterable[tuple[str, bytes]], stamp: tuple[int, ...] = STAMP) -> bytes:
    """A `.7z` that is the same bytes whenever its content and `stamp` are.

    `entries` are (name, bytes) pairs in the order they go in. Every entry carries
    the same fixed time and mode 0644, and one LZMA2 filter level, so nothing of
    the machine or of the day reaches the archive.
    """
    buffer = io.BytesIO()
    names: set[str] = set()
    with _writer_class(stamp)(buffer, mode="w", filters=FILTERS) as archive:
        for name, data in entries:
            normalized = Path(name).as_posix()
            if normalized in names:
                raise ValueError(f"duplicate archive member: {normalized}")
            names.add(normalized)
            archive.writestr(data, normalized)
    return buffer.getvalue()


def sevenzip_pack(pack: Path, stamp: tuple[int, ...] = STAMP) -> Path:
    """The pack folder as a `.7z` next to it (top level = the folder's name)."""
    out = pack.with_suffix(".7z")
    out.write_bytes(sevenzip_bytes(
        ((path.relative_to(pack.parent).as_posix(), path.read_bytes())
         for path in sorted(pack.rglob("*")) if path.is_file()), stamp=stamp))
    return out


def write_archive(path: Path, files: Mapping[str, bytes] | Iterable[tuple[str, bytes]],
                  stamp: tuple[int, ...] = STAMP) -> Path:
    """Write `files` as a deterministic `.7z` at `path` (parents created)."""
    entries = files.items() if isinstance(files, Mapping) else files
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(sevenzip_bytes(entries, stamp=stamp))
    return path


# ---------------------------------------------------------------------------- reading
@dataclass(frozen=True)
class MemberInfo:
    """One member of a `.7z`: what the suite's `ZipInfo`-shaped code asks for."""

    filename: str
    is_directory: bool = False
    uncompressed: int = 0

    def is_dir(self) -> bool:
        return self.is_directory

    @property
    def file_size(self) -> int:
        return self.uncompressed

    @property
    def compress_size(self) -> int:
        return self.uncompressed


class _MemoryWriter(Py7zIO):
    def __init__(self) -> None:
        self.bio = io.BytesIO()

    def write(self, s: bytes) -> int:
        return self.bio.write(s)

    def read(self, size: int | None = None) -> bytes:
        return self.bio.read(size)

    def seek(self, offset: int, whence: int = 0) -> int:
        return self.bio.seek(offset, whence)

    def flush(self) -> None:
        self.bio.flush()

    def size(self) -> int:
        return self.bio.getbuffer().nbytes


class _MemoryFactory(WriterFactory):
    def __init__(self) -> None:
        self.products: dict[str, _MemoryWriter] = {}

    def create(self, filename: str) -> _MemoryWriter:
        writer = _MemoryWriter()
        self.products[filename] = writer
        return writer


_SEVENZIP_MAGIC = b"7z\xbc\xaf\x27\x1c"


def _kind(path: Path) -> str:
    """`7z` or `zip`, from the magic bytes (the suffix is a fallback)."""
    try:
        with path.open("rb") as handle:
            head = handle.read(8)
    except OSError:
        head = b""
    if head.startswith(_SEVENZIP_MAGIC):
        return "7z"
    if head.startswith(b"PK"):
        return "zip"
    suffix = path.suffix.lower()
    if suffix == ".7z":
        return "7z"
    if suffix == ".zip":
        return "zip"
    raise ValueError(f"{path}: not a .7z or .zip archive")


class Archive:
    """Read-only access to a `.7z` or `.zip` with the small `ZipFile` surface."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self._closed = False
        self._zip: zipfile.ZipFile | None = None
        self._names: list[str] = []
        self._infos: list = []
        self._data: dict[str, bytes] | None = None
        if _kind(self.path) == "zip":
            self._zip = zipfile.ZipFile(self.path)
            self._names = self._zip.namelist()
            self._infos = self._zip.infolist()
        else:
            with py7zr.SevenZipFile(self.path, mode="r") as archive:
                listed = archive.list()
            self._names = [info.filename for info in listed]
            self._infos = [MemberInfo(info.filename, info.is_directory, info.uncompressed)
                           for info in listed]

    # -- ZipFile-shaped surface
    def namelist(self) -> list[str]:
        return list(self._names)

    @property
    def kind(self) -> str:
        return "zip" if self._zip is not None else "7z"

    def infolist(self) -> list:
        return list(self._infos)

    def _load(self) -> dict[str, bytes]:
        if self._data is None:
            factory = _MemoryFactory()
            with py7zr.SevenZipFile(self.path, mode="r") as archive:
                archive.extract(targets=self._names, factory=factory)
            self._data = {name: factory.products[name].bio.getvalue()
                          for name in self._names if name in factory.products}
        return self._data

    def read(self, name) -> bytes:
        if self._closed:
            raise ValueError(f"{self.path}: attempt to read from a closed archive")
        key = name.filename if hasattr(name, "filename") else name
        if self._zip is not None:
            return self._zip.read(key)
        data = self._load()
        try:
            return data[key]
        except KeyError:
            raise KeyError(f"{self.path}: no member named {key!r}") from None

    def testzip(self) -> str | None:
        """The first bad member, or None: the archive reads back clean."""
        if self._closed:
            raise ValueError(f"{self.path}: attempt to read from a closed archive")
        if self._zip is not None:
            return self._zip.testzip()
        with py7zr.SevenZipFile(self.path, mode="r") as archive:
            return archive.testzip()

    def close(self) -> None:
        if self._zip is not None:
            self._zip.close()
        self._data = None
        self._closed = True

    def __enter__(self) -> "Archive":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
