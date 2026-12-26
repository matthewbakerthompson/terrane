"""What a reader will unpack before it refuses.

The file readers (Visio, Excel, draw.io, ArchiMate) were written for a file a
person chose on their own machine. But a file can come from anyone, or be
uploaded to a shared server, and two small files can exhaust the memory: a
zip that lists a handful of bytes and inflates to gigabytes, and an XML
document whose nested entities expand a few lines into gigabytes. The
readers open archives, read members and parse XML through here, so the
limits are in one place.
"""

from __future__ import annotations

import codecs
import io
import zipfile
import zlib
from typing import Union
from xml.etree import ElementTree

MAX_MEMBERS = 10_000
#: What one member and one archive may unpack to. The trees and rows a
#: reader builds from a sheet are about nineteen times its bytes, so at 256
#: and 512 MB a 1 MB upload could take several gigabytes; an inventory is
#: thousands of rows, a few megabytes.
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_UNPACKED_BYTES = 128 * 1024 * 1024

#: The bytes read so far from an archive, kept on the archive itself.
_READ = "_terrane_bytes_read"


class TooLarge(ValueError):
    """The file asks for more than a reader will unpack."""


def open_archive(data: bytes) -> zipfile.ZipFile:
    """The archive, once its listing is within bounds. `BadZipFile` passes
    through as it always did. The sum of the sizes the listing declares is
    the cheap first refusal; `read_member` counts what is read."""
    archive = zipfile.ZipFile(io.BytesIO(data))
    infos = archive.infolist()
    if len(infos) > MAX_MEMBERS:
        raise TooLarge("the file lists %d members; a reader takes at most %d" % (len(infos), MAX_MEMBERS))
    if sum(i.file_size for i in infos) > MAX_UNPACKED_BYTES:
        raise TooLarge("the file unpacks past %d bytes" % MAX_UNPACKED_BYTES)
    setattr(archive, _READ, 0)
    return archive


def read_member(archive: zipfile.ZipFile, name: str) -> bytes:
    """One member's bytes, stopping at the limit: a header's declared size
    can lie, so the read itself is what is bounded. And every read of the
    archive counts against its total, since one member can be read more
    than once: a workbook whose many sheets all name one member read it
    whole each time, the declared sum within the total and the reads not."""
    already = getattr(archive, _READ, 0)
    room = max(0, MAX_UNPACKED_BYTES - already)
    with archive.open(name) as member:
        body = member.read(min(MAX_MEMBER_BYTES, room) + 1)
    if len(body) > MAX_MEMBER_BYTES:
        raise TooLarge("%s unpacks past %d bytes" % (name, MAX_MEMBER_BYTES))
    if len(body) > room:
        raise TooLarge("the file unpacks past %d bytes" % MAX_UNPACKED_BYTES)
    setattr(archive, _READ, already + len(body))
    return body


def _as_text(raw: bytes) -> str:
    """The document's characters, for scanning only. The encoding is worked
    out the way an XML parser starts: a byte-order mark, else the two
    unmarked UTF-16 shapes, else UTF-8. Scanning the raw bytes, or decoding
    them wrongly with errors ignored, let a UTF-16 document hide its
    declaration from the check while the parser still read it."""
    for mark, encoding in ((codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
                           (codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF16_LE, "utf-16"),
                           (codecs.BOM_UTF16_BE, "utf-16")):
        if raw.startswith(mark):
            return raw.decode(encoding)
    if raw.startswith(b"<\x00"):
        return raw.decode("utf-16-le")
    if raw.startswith(b"\x00<"):
        return raw.decode("utf-16-be")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        # An 8-bit encoding the XML declaration names (Latin-1, say): the
        # words scanned for are ASCII, which every such encoding shares.
        return raw.decode("latin-1")


def parse_xml(text: Union[str, bytes]) -> ElementTree.Element:
    """The document's root. A declaration of entities is how a few lines
    become gigabytes, and none of the formats read here needs one."""
    scanned = _as_text(text) if isinstance(text, bytes) else text
    if "<!DOCTYPE" in scanned or "<!ENTITY" in scanned:
        raise ValueError("a document type declaration is not read")
    return ElementTree.fromstring(text)


def inflate(data: bytes, wbits: int) -> bytes:
    """Deflated bytes, stopping at the limit: a few kilobytes of zlib can
    stand for gigabytes, and `zlib.decompress` has no ceiling. A stream
    cut short is refused as `zlib.decompress` refused it: the object
    returns what it could and says so only in `eof`, and a page cut short
    read as its first half. Bytes after the end are ignored, as they were."""
    inflater = zlib.decompressobj(wbits)
    body = inflater.decompress(data, MAX_MEMBER_BYTES + 1)
    if len(body) > MAX_MEMBER_BYTES:
        raise TooLarge("the compressed text unpacks past %d bytes" % MAX_MEMBER_BYTES)
    if not inflater.eof:
        raise zlib.error("Error -5 while decompressing data: incomplete or truncated stream")
    return body
