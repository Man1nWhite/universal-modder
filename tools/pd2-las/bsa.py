"""Read the Bethesda Archive format used by the No Beard Geralt source.

This deliberately supports only BSA v104's folder/file table and the zlib payloads
in the tracked archive. It is not a general Skyrim asset extractor: unsupported flags,
truncated tables, suspicious paths, or size mismatches fail closed.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass


class BsaError(ValueError):
    """A BSA this narrow reader will not guess about."""


@dataclass(frozen=True)
class BsaFile:
    """One extracted path and its verified uncompressed bytes."""

    path: str
    data: bytes


def read_bsa(data: bytes) -> list[BsaFile]:
    """List and decompress the file records in a v104 BSA, preserving its folder paths."""
    if len(data) < 36:
        raise BsaError(f"truncated header: {len(data)} bytes, need 36")
    magic, version, folder_record_offset, flags, folder_count, file_count, folder_name_bytes, \
        file_name_bytes, file_flags = struct.unpack_from("<4s8I", data)
    if magic != b"BSA\0":
        raise BsaError(f"bad magic {magic!r}")
    if version != 104:
        raise BsaError(f"version {version}: only v104 is read")
    if folder_record_offset != 36:
        raise BsaError(f"folder records start at {folder_record_offset}, expected 36")
    if not flags & 0x1 or not flags & 0x2:
        raise BsaError("folder names and file names must both be present")
    if flags & 0x100:
        raise BsaError("embedded file names are not supported")
    if folder_count > file_count or file_count > 100_000:
        raise BsaError(f"implausible folder/file counts {folder_count}/{file_count}")
    if file_flags & ~0x3:
        raise BsaError(f"file flags {file_flags:#x} are not supported")

    at = folder_record_offset
    folders: list[tuple[int, int, int]] = []
    for index in range(folder_count):
        if at + 16 > len(data):
            raise BsaError(f"truncated folder record {index} at {at}")
        record = struct.unpack_from("<QII", data, at)
        folders.append(record)
        at += 16
    if sum(count for _hash, count, _offset in folders) != file_count:
        raise BsaError("folder file counts do not add up to the header's file count")

    folder_names_seen = 0
    file_records: list[tuple[str, int, int, int]] = []
    for index, (_folder_hash, count, _folder_offset) in enumerate(folders):
        if at >= len(data):
            raise BsaError(f"missing folder-name prefix for folder {index}")
        name_length = data[at]
        at += 1
        if name_length < 1 or at + name_length > len(data):
            raise BsaError(f"folder {index} name length {name_length} is invalid")
        name_bytes = data[at:at + name_length]
        at += name_length
        folder_names_seen += name_length
        if not name_bytes.endswith(b"\0"):
            raise BsaError(f"folder {index} name is not NUL terminated")
        try:
            folder = name_bytes[:-1].decode("ascii").replace("\\", "/").strip("/")
        except UnicodeDecodeError as exc:
            raise BsaError(f"folder {index} name is not ASCII") from exc
        if not folder or any(part in (".", "..") for part in folder.split("/")):
            raise BsaError(f"unsafe folder name {folder!r}")
        for item in range(count):
            if at + 16 > len(data):
                raise BsaError(f"truncated file record {item} in folder {folder!r}")
            _file_hash, size_flags, offset = struct.unpack_from("<QII", data, at)
            file_records.append((folder, size_flags, offset, at))
            at += 16
    if folder_names_seen != folder_name_bytes:
        raise BsaError(f"folder names take {folder_names_seen} bytes, header says {folder_name_bytes}")
    if at + file_name_bytes > len(data):
        raise BsaError("file-name table runs past the end of the BSA")
    raw_names = data[at:at + file_name_bytes]
    names = raw_names.split(b"\0")
    if names and names[-1] == b"":
        names.pop()
    if len(names) != file_count:
        raise BsaError(f"file-name table has {len(names)} names, expected {file_count}")
    if any(not name for name in names):
        raise BsaError("file-name table contains an empty name")

    default_compressed = bool(flags & 0x4)
    result: list[BsaFile] = []
    for index, ((folder, size_flags, offset, record_at), name_bytes) in enumerate(zip(file_records, names)):
        try:
            name = name_bytes.decode("ascii").replace("\\", "/")
        except UnicodeDecodeError as exc:
            raise BsaError(f"file name {index} is not ASCII") from exc
        if "/" in name or name in ("", ".", ".."):
            raise BsaError(f"unsafe file name {name!r} in {folder!r}")
        if size_flags & 0x80000000:
            raise BsaError(f"file record {record_at} uses an unsupported size flag")
        stored_size = size_flags & 0x3FFFFFFF
        compressed = default_compressed ^ bool(size_flags & 0x40000000)
        end = offset + stored_size
        if offset < at + file_name_bytes or end > len(data):
            raise BsaError(f"file {folder}/{name} payload {offset}:{end} is outside the BSA")
        payload = data[offset:end]
        if compressed:
            if len(payload) < 4:
                raise BsaError(f"compressed file {folder}/{name} has no expanded-size word")
            expected_size, = struct.unpack_from("<I", payload)
            try:
                contents = zlib.decompress(payload[4:])
            except zlib.error as exc:
                raise BsaError(f"cannot decompress {folder}/{name}: {exc}") from exc
            if len(contents) != expected_size:
                raise BsaError(f"{folder}/{name} expands to {len(contents)} bytes, header says {expected_size}")
        else:
            contents = payload
        result.append(BsaFile(f"{folder}/{name}", contents))

    paths = [item.path for item in result]
    if len(paths) != len(set(paths)):
        raise BsaError("duplicate path in the BSA file table")
    return result
