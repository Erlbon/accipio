"""What a finished file really is, from its first bytes.

Only used when the name gave no type the rules know: a link called ``download`` or ``file.bin`` that a
server sent as ``application/octet-stream``. The extension found here lets the rules place the file again
(and the file open with a double-click). A file with a known extension is never second-guessed.
"""
from __future__ import annotations

import zipfile
from typing import Optional

_SIGNATURES = [
    (0, b"%PDF-", "pdf"),
    (0, b"MZ", "exe"),
    (0, b"\x89PNG\r\n\x1a\n", "png"),
    (0, b"\xff\xd8\xff", "jpg"),
    (0, b"GIF87a", "gif"),
    (0, b"GIF89a", "gif"),
    (0, b"7z\xbc\xaf\x27\x1c", "7z"),
    (0, b"Rar!\x1a\x07", "rar"),
    (0, b"\x1f\x8b", "gz"),
    (0, b"BZh", "bz2"),
    (0, b"\xfd7zXZ\x00", "xz"),
    (0, b"\x28\xb5\x2f\xfd", "zst"),
    (0, b"ID3", "mp3"),
    (0, b"fLaC", "flac"),
    (0, b"OggS", "ogg"),
    (257, b"ustar", "tar"),
]


def _zip_kind(path: str) -> str:
    """A zip can be an epub, a comic, an Office file or a plain archive: look at what is inside."""
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if "mimetype" in names:
                kind = archive.read("mimetype")[:64].strip()
                if kind == b"application/epub+zip":
                    return "epub"
    except (zipfile.BadZipFile, OSError, KeyError):
        return "zip"
    lower = [n.lower() for n in names]
    if any(n.startswith("word/") for n in lower):
        return "docx"
    if any(n.startswith("xl/") for n in lower):
        return "xlsx"
    if any(n.startswith("ppt/") for n in lower):
        return "pptx"
    files = [n for n in lower if not n.endswith("/")]
    pictures = [n for n in files if n.rsplit(".", 1)[-1] in ("jpg", "jpeg", "png", "webp", "gif", "avif")]
    # card 140: one photo and a text file is a zip, not a comic book; a comic has pages (or a ComicInfo.xml)
    if pictures and ("comicinfo.xml" in files or (len(pictures) >= 3 and len(pictures) >= len(files) - 1)):
        return "cbz"
    return "zip"


# MPEG audio frame headers (code review card 140: the UTF-16 byte order mark FF FE passed a two-byte test)
_BITRATES = {  # (version is MPEG-1, layer) -> kbit/s by index
    (True, 1): (0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448),
    (True, 2): (0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384),
    (True, 3): (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
    (False, 1): (0, 32, 48, 56, 64, 80, 96, 112, 128, 144, 160, 176, 192, 224, 256),
    (False, 2): (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
    (False, 3): (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
}
_SAMPLE_RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}


def _frame(data: bytes, at: int) -> Optional[tuple]:
    """(version, layer, sample rate, frame length) of a valid MPEG audio frame header at ``at``, else None."""
    if at + 4 > len(data) or data[at] != 0xFF or data[at + 1] & 0xE0 != 0xE0:
        return None
    version, layer_bits = (data[at + 1] >> 3) & 3, (data[at + 1] >> 1) & 3
    bitrate_index, rate_index, padding = data[at + 2] >> 4, (data[at + 2] >> 2) & 3, (data[at + 2] >> 1) & 1
    if version == 1 or layer_bits == 0 or bitrate_index in (0, 15) or rate_index == 3:
        return None
    layer = 4 - layer_bits
    bitrate = _BITRATES[(version == 3, layer)][bitrate_index] * 1000
    rate = _SAMPLE_RATES[version][rate_index]
    if layer == 1:
        length = (12 * bitrate // rate + padding) * 4
    else:
        length = (144 if layer == 2 or version == 3 else 72) * bitrate // rate + padding
    return version, layer, rate, length


def _mpeg_frames(path: str) -> bool:
    """Two MPEG audio frames in a row at the start of the file: a bare MP3 (no ID3 tag)."""
    try:
        with open(path, "rb") as f:
            data = f.read(8192)
    except OSError:
        return False
    first = _frame(data, 0)
    if first is None or first[3] < 4:
        return False
    second = _frame(data, first[3])
    return second is not None and second[:3] == first[:3]


def sniff(path: str) -> Optional[str]:
    """The extension (no dot) the content shows, or None when it is not recognised or cannot be read."""
    try:
        with open(path, "rb") as f:
            head = f.read(512)
    except OSError:
        return None
    if head.startswith(b"PK\x03\x04") or head.startswith(b"PK\x05\x06"):
        return _zip_kind(path)
    if head[4:8] == b"ftyp":
        brand = head[8:12]
        return "m4a" if brand in (b"M4A ", b"M4B ") else "mov" if brand == b"qt  " else "mp4"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "webm" if b"webm" in head[:64] else "mkv"
    if head.startswith(b"RIFF") and head[8:12] in (b"WAVE", b"AVI "):
        return "wav" if head[8:12] == b"WAVE" else "avi"
    if _mpeg_frames(path):
        return "mp3"                                   # MPEG audio frames with no ID3 tag
    for offset, magic, ext in _SIGNATURES:
        if head[offset:offset + len(magic)] == magic:
            return ext
    return None
