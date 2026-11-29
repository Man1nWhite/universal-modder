"""Strict provenance manifest reader for imports kept under ``references/``.

A manifest names the source URL and archive, hashes each extracted path (including files
inside a nested BSA), and enumerates what the build converts or deliberately leaves out.
The table format is intentionally plain text so it stays reviewable in diffs and can be
rehash-updated offline.
"""
from __future__ import annotations

import hashlib
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import bsa

FORMAT = "PACK-SOURCE|1"
MANIFEST_HEADER = "PATH|TYPE|SIZE|SHA256|DISPOSITION"
DROPPED_HEADER = "PATH|TYPE|REASON"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class SourceManifestError(ValueError):
    """A source manifest is malformed, incomplete, or no longer describes its archive."""


@dataclass(frozen=True)
class ManifestEntry:
    path: str
    kind: str
    size: int
    sha256: str
    disposition: str


@dataclass(frozen=True)
class DroppedEntry:
    path: str
    kind: str
    reason: str


@dataclass(frozen=True)
class PackSource:
    """One parsed ``SOURCE.txt`` and the archive-relative fields it records."""

    path: Path
    fields: dict[str, str]
    missing: tuple[tuple[str, str], ...]
    manifest: tuple[ManifestEntry, ...]
    dropped: tuple[DroppedEntry, ...]

    @property
    def mod(self) -> str:
        return self.fields["MOD"]

    @property
    def url(self) -> str:
        return self.fields["URL"]

    @property
    def archive(self) -> Path:
        return self.path.parent / self.fields["ARCHIVE"]

    @property
    def bsa_member(self) -> str:
        return self.fields["BSA_MEMBER"]


def _clean_line(line: str) -> str:
    return line.strip("\r\n")


def parse_source(path: Path | str) -> PackSource:
    """Parse one strict SOURCE.txt; an incomplete final table is always an error."""
    path = Path(path)
    try:
        lines = [_clean_line(line) for line in path.read_text(encoding="utf-8").splitlines()]
    except (OSError, UnicodeError) as exc:
        raise SourceManifestError(f"{path}: cannot read UTF-8 manifest: {exc}") from exc
    if not lines or lines[0] != FORMAT:
        raise SourceManifestError(f"{path}: expected first line {FORMAT!r}")

    fields: dict[str, str] = {}
    missing: list[tuple[str, str]] = []
    manifest: list[ManifestEntry] = []
    dropped: list[DroppedEntry] = []
    state = "header"
    saw_manifest_end = False
    saw_dropped_end = False
    table_header_seen = False

    for line_no, raw in enumerate(lines[1:], 2):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if state == "header":
            if line == "MANIFEST":
                state = "manifest"
                table_header_seen = False
                continue
            parts = line.split("|")
            if parts[0] == "MISSING":
                if len(parts) != 3 or not all(parts[1:]):
                    raise SourceManifestError(f"{path}:{line_no}: malformed MISSING record")
                missing.append((parts[1], parts[2]))
                continue
            if len(parts) != 2 or not parts[0] or not parts[1]:
                raise SourceManifestError(f"{path}:{line_no}: malformed header field")
            key, value = parts
            if key in fields:
                raise SourceManifestError(f"{path}:{line_no}: duplicate field {key!r}")
            fields[key] = value
        elif state == "manifest":
            if line == "END MANIFEST":
                if not table_header_seen:
                    raise SourceManifestError(f"{path}:{line_no}: missing manifest table header")
                state = "between"
                saw_manifest_end = True
                continue
            if not table_header_seen:
                if line != MANIFEST_HEADER:
                    raise SourceManifestError(f"{path}:{line_no}: expected {MANIFEST_HEADER!r}")
                table_header_seen = True
                continue
            parts = line.split("|")
            if len(parts) != 5:
                raise SourceManifestError(f"{path}:{line_no}: manifest row needs 5 fields")
            item_path, kind, size_text, digest, disposition = parts
            if not item_path or kind not in ("FILE", "DIR") or not disposition:
                raise SourceManifestError(f"{path}:{line_no}: invalid manifest path/type/disposition")
            if not size_text.isascii() or not size_text.isdecimal():
                raise SourceManifestError(f"{path}:{line_no}: invalid byte size {size_text!r}")
            if not _HEX64.fullmatch(digest):
                raise SourceManifestError(f"{path}:{line_no}: SHA-256 must be 64 lowercase hex digits")
            size = int(size_text)
            if kind == "DIR" and (size != 0 or digest != EMPTY_SHA256):
                raise SourceManifestError(f"{path}:{line_no}: directories use size 0 and the empty hash")
            manifest.append(ManifestEntry(item_path, kind, size, digest, disposition))
        elif state == "between":
            if line != "DROPPED":
                raise SourceManifestError(f"{path}:{line_no}: expected DROPPED table")
            state = "dropped"
            table_header_seen = False
        elif state == "dropped":
            if line == "END DROPPED":
                if not table_header_seen:
                    raise SourceManifestError(f"{path}:{line_no}: missing dropped table header")
                state = "done"
                saw_dropped_end = True
                continue
            if not table_header_seen:
                if line != DROPPED_HEADER:
                    raise SourceManifestError(f"{path}:{line_no}: expected {DROPPED_HEADER!r}")
                table_header_seen = True
                continue
            parts = line.split("|")
            if len(parts) != 3:
                raise SourceManifestError(f"{path}:{line_no}: dropped row needs 3 fields")
            item_path, kind, reason = parts
            if not item_path or kind not in ("FILE", "DIR") or not reason:
                raise SourceManifestError(f"{path}:{line_no}: invalid dropped path/type/reason")
            dropped.append(DroppedEntry(item_path, kind, reason))
        else:
            raise SourceManifestError(f"{path}:{line_no}: data after END DROPPED")

    if state != "done" or not saw_manifest_end or not saw_dropped_end:
        raise SourceManifestError(f"{path}: truncated manifest (MANIFEST/DROPPED end marker missing)")
    required = {"MOD", "URL", "ARCHIVE", "ARCHIVE_SHA256", "BSA_MEMBER", "BSA_SHA256",
                "BSA_SIZE", "EXTRACTED_ENTRIES", "DROPPED_ENTRIES", "FILE_COUNT", "DIR_COUNT"}
    absent = sorted(required - fields.keys())
    if absent:
        raise SourceManifestError(f"{path}: missing fields: {', '.join(absent)}")
    if not fields["MOD"].strip() or not fields["URL"].startswith(("https://", "http://")):
        raise SourceManifestError(f"{path}: MOD and an http(s) URL are required")
    if Path(fields["ARCHIVE"]).name != fields["ARCHIVE"] or not fields["ARCHIVE"].lower().endswith(".zip"):
        raise SourceManifestError(f"{path}: ARCHIVE must be one ZIP filename beside SOURCE.txt")
    if Path(fields["BSA_MEMBER"]).name != fields["BSA_MEMBER"]:
        raise SourceManifestError(f"{path}: BSA_MEMBER must be a member basename")
    for key in ("ARCHIVE_SHA256", "BSA_SHA256"):
        if not _HEX64.fullmatch(fields[key]):
            raise SourceManifestError(f"{path}: {key} must be 64 lowercase hex digits")
    for key in ("BSA_SIZE", "EXTRACTED_ENTRIES", "DROPPED_ENTRIES", "FILE_COUNT", "DIR_COUNT"):
        if not fields[key].isascii() or not fields[key].isdecimal():
            raise SourceManifestError(f"{path}: {key} must be a non-negative integer")
    if len(manifest) != int(fields["EXTRACTED_ENTRIES"]):
        raise SourceManifestError(f"{path}: EXTRACTED_ENTRIES says {fields['EXTRACTED_ENTRIES']}, "
                                  f"MANIFEST has {len(manifest)} rows")
    if len(dropped) != int(fields["DROPPED_ENTRIES"]):
        raise SourceManifestError(f"{path}: DROPPED_ENTRIES says {fields['DROPPED_ENTRIES']}, "
                                  f"DROPPED has {len(dropped)} rows")
    if sum(row.kind == "FILE" for row in manifest) != int(fields["FILE_COUNT"]):
        raise SourceManifestError(f"{path}: FILE_COUNT does not match MANIFEST")
    if sum(row.kind == "DIR" for row in manifest) != int(fields["DIR_COUNT"]):
        raise SourceManifestError(f"{path}: DIR_COUNT does not match MANIFEST")
    manifest_paths = [(row.path, row.kind) for row in manifest]
    dropped_paths = [(row.path, row.kind) for row in dropped]
    if len(manifest_paths) != len(set(manifest_paths)):
        raise SourceManifestError(f"{path}: duplicate path/type in MANIFEST")
    if len(dropped_paths) != len(set(dropped_paths)):
        raise SourceManifestError(f"{path}: duplicate path/type in DROPPED")
    if set(manifest_paths) != set(dropped_paths):
        raise SourceManifestError(f"{path}: DROPPED paths do not exactly cover MANIFEST")
    if not missing:
        raise SourceManifestError(f"{path}: MISSING must record unavailable NIF texture references")
    return PackSource(path, fields, tuple(missing), tuple(manifest), tuple(dropped))


def _disposition(path: str, kind: str) -> str:
    if kind == "DIR":
        return "DIRECTORY"
    if path.startswith("BSA!"):
        return "UNUSED"
    used = (
        "ZIP!meshes/tw3_armor/geralt/geralt_head.nif",
        "ZIP!textures/actors/geralt/geralt_head_bm-2.dds",
        "ZIP!textures/actors/geralt/geralt_head_nm.dds",
        "ZIP!textures/actors/geralt/geralt_head_mm.dds",
        "ZIP!textures/actors/geralt/eyes_bm.dds",
        "ZIP!textures/actors/geralt/eyes_nm.dds",
        "ZIP!textures/actors/geralt/eyelashes.dds",
        "ZIP!textures/actors/geralt/hair_d.dds",
        "ZIP!textures/actors/geralt/beard_n.dds",
    )
    return "CONVERTED" if path in used else "UNUSED"


def _drop_reason(kind: str, disposition: str) -> str:
    if kind == "DIR":
        return "directory entry; no directory is copied into the mod"
    if disposition == "CONVERTED":
        return "source is converted by the builder; the original file is not shipped"
    return "not used by the Geralt v2 builder; deliberately not shipped"


def archive_inventory(archive_path: Path | str, bsa_member: str) -> tuple[list[ManifestEntry], bytes]:
    """Hash every extracted ZIP/BSA path; the BSA container itself is recorded separately."""
    archive_path = Path(archive_path)
    try:
        with zipfile.ZipFile(archive_path) as archive:
            infos = archive.infolist()
            bsa_infos = [info for info in infos
                         if info.filename.replace("\\", "/").strip("/") == bsa_member]
            if len(bsa_infos) != 1 or bsa_infos[0].is_dir():
                raise SourceManifestError(f"{archive_path}: expected one BSA member {bsa_member!r}")
            bsa_bytes = archive.read(bsa_infos[0])
            entries: list[tuple[str, str, bytes]] = []
            for info in infos:
                name = info.filename.replace("\\", "/")
                if name.strip("/") == bsa_member:
                    continue
                if info.is_dir():
                    entries.append(("ZIP!" + name.rstrip("/"), "DIR", b""))
                else:
                    entries.append(("ZIP!" + name, "FILE", archive.read(info)))
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise SourceManifestError(f"{archive_path}: cannot inventory ZIP: {exc}") from exc
    try:
        for item in bsa.read_bsa(bsa_bytes):
            entries.append(("BSA!" + item.path, "FILE", item.data))
    except bsa.BsaError as exc:
        raise SourceManifestError(f"{archive_path}!{bsa_member}: {exc}") from exc

    rows = []
    for path, kind, payload in sorted(entries, key=lambda row: row[0]):
        disposition = _disposition(path, kind)
        rows.append(ManifestEntry(path, kind, len(payload), hashlib.sha256(payload).hexdigest(), disposition))
    keys = [(row.path, row.kind) for row in rows]
    if len(keys) != len(set(keys)):
        raise SourceManifestError(f"{archive_path}: extracted paths collide")
    return rows, bsa_bytes


def render_source(fields: dict[str, str], missing: Iterable[tuple[str, str]],
                  manifest: Iterable[ManifestEntry]) -> str:
    """Render canonical, fully rehashed SOURCE.txt text from source metadata and archive rows."""
    manifest = tuple(manifest)
    dropped = tuple(DroppedEntry(row.path, row.kind, _drop_reason(row.kind, row.disposition))
                    for row in manifest)
    values = dict(fields)
    values["EXTRACTED_ENTRIES"] = str(len(manifest))
    values["DROPPED_ENTRIES"] = str(len(dropped))
    values["FILE_COUNT"] = str(sum(row.kind == "FILE" for row in manifest))
    values["DIR_COUNT"] = str(sum(row.kind == "DIR" for row in manifest))
    keys = ("MOD", "URL", "ARCHIVE", "ARCHIVE_SHA256", "BSA_MEMBER", "BSA_SHA256", "BSA_SIZE",
            "EXTRACTED_ENTRIES", "DROPPED_ENTRIES", "FILE_COUNT", "DIR_COUNT")
    out = [FORMAT]
    out.extend(f"{key}|{values[key]}" for key in keys)
    out.extend(f"MISSING|{path}|{reason}" for path, reason in missing)
    out.extend(["MANIFEST", MANIFEST_HEADER])
    out.extend(f"{r.path}|{r.kind}|{r.size}|{r.sha256}|{r.disposition}" for r in manifest)
    out.extend(["END MANIFEST", "DROPPED", DROPPED_HEADER])
    out.extend(f"{r.path}|{r.kind}|{r.reason}" for r in dropped)
    out.extend(["END DROPPED", ""])
    return "\n".join(out)


def update_source(path: Path | str) -> PackSource:
    """Rehash the named archive and rewrite its two tables while keeping source metadata."""
    path = Path(path)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise SourceManifestError(f"{path}: cannot read metadata: {exc}") from exc
    if not lines or lines[0].strip() != FORMAT:
        raise SourceManifestError(f"{path}: expected first line {FORMAT!r}")
    fields: dict[str, str] = {}
    missing = []
    for line_no, raw in enumerate(lines[1:], 2):
        line = raw.strip()
        if line == "MANIFEST":
            break
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        if parts[0] == "MISSING" and len(parts) == 3:
            missing.append((parts[1], parts[2]))
            continue
        if len(parts) == 2 and parts[0] not in fields:
            fields[parts[0]] = parts[1]
        else:
            raise SourceManifestError(f"{path}:{line_no}: malformed or duplicate source metadata")
    if "ARCHIVE" not in fields or "BSA_MEMBER" not in fields or "MOD" not in fields or "URL" not in fields:
        raise SourceManifestError(f"{path}: MOD, URL, ARCHIVE and BSA_MEMBER must precede MANIFEST")
    archive_path = path.parent / fields["ARCHIVE"]
    if not archive_path.is_file():
        raise SourceManifestError(f"{path}: source archive is missing: {archive_path}")
    archive_digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    manifest, bsa_bytes = archive_inventory(archive_path, fields["BSA_MEMBER"])
    fields["ARCHIVE_SHA256"] = archive_digest
    fields["BSA_SHA256"] = hashlib.sha256(bsa_bytes).hexdigest()
    fields["BSA_SIZE"] = str(len(bsa_bytes))
    path.write_text(render_source(fields, missing, manifest), encoding="utf-8", newline="\n")
    return parse_source(path)


def verify_source(source: PackSource | Path | str) -> tuple[int, int]:
    """Verify archive, BSA container, expanded paths, hashes, and DROP reasons."""
    if not isinstance(source, PackSource):
        source = parse_source(source)
    if not source.archive.is_file():
        raise SourceManifestError(f"{source.path}: archive is missing: {source.archive}")
    archive_digest = hashlib.sha256(source.archive.read_bytes()).hexdigest()
    if archive_digest != source.fields["ARCHIVE_SHA256"]:
        raise SourceManifestError(f"{source.path}: {source.archive.name} sha256 is {archive_digest}, "
                                  f"manifest says {source.fields['ARCHIVE_SHA256']}")
    actual, bsa_bytes = archive_inventory(source.archive, source.bsa_member)
    if len(bsa_bytes) != int(source.fields["BSA_SIZE"]):
        raise SourceManifestError(f"{source.path}: BSA size is {len(bsa_bytes)}, "
                                  f"manifest says {source.fields['BSA_SIZE']}")
    bsa_digest = hashlib.sha256(bsa_bytes).hexdigest()
    if bsa_digest != source.fields["BSA_SHA256"]:
        raise SourceManifestError(f"{source.path}: {source.bsa_member} sha256 is {bsa_digest}, "
                                  f"manifest says {source.fields['BSA_SHA256']}")
    if tuple(actual) != source.manifest:
        expected_by_path = {(row.path, row.kind): row for row in source.manifest}
        actual_by_path = {(row.path, row.kind): row for row in actual}
        missing = sorted(set(expected_by_path) - set(actual_by_path))
        added = sorted(set(actual_by_path) - set(expected_by_path))
        changed = sorted(key for key in set(expected_by_path) & set(actual_by_path)
                         if expected_by_path[key] != actual_by_path[key])
        detail = []
        if missing:
            detail.append(f"missing {missing[:3]}")
        if added:
            detail.append(f"new {added[:3]}")
        if changed:
            detail.append(f"changed {changed[:3]}")
        raise SourceManifestError(f"{source.path}: MANIFEST differs from archive: {'; '.join(detail)}")
    expected_dropped = tuple(DroppedEntry(row.path, row.kind, _drop_reason(row.kind, row.disposition))
                             for row in actual)
    if source.dropped != expected_dropped:
        raise SourceManifestError(f"{source.path}: DROPPED paths or reasons differ from the manifest policy")
    return sum(row.kind == "FILE" for row in actual), sum(row.kind == "DIR" for row in actual)


def source_manifests(root: Path | str) -> list[Path]:
    """All tracked-style SOURCE.txt files below a references root, sorted by path."""
    return sorted(Path(root).rglob("SOURCE.txt"))
