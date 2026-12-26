"""Words into XML: the one door every writer of SVG, HTML and XML puts a
value through.

The standard library's escaping turns `<`, `&` and a quote into words, and
passes a control character through, which XML 1.0 has no way to write at all:
one in a record's name made a picture, a deck or a workbook that would not
open. And a value taken for safe is how a palette's color closed the attribute
it was in and brought a script along. So a value that is not the engine's own
goes through here, whatever it is thought to hold.
"""

from __future__ import annotations

import re
from typing import Mapping
from xml.sax import saxutils

#: What XML 1.0 cannot hold: the control characters but tab, line feed and
#: carriage return, half of a surrogate pair, and the two non-characters.
_NOT_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def clean(value: object) -> str:
    """The value as text, without the characters XML cannot hold."""
    return _NOT_XML.sub("", str(value))


def escape(value: object, entities: Mapping[str, str] = {}) -> str:
    """The value as text between tags; `entities` more to replace."""
    return saxutils.escape(clean(value), dict(entities))


def attr(value: object) -> str:
    """The value inside a double-quoted attribute, which it cannot close."""
    return escape(value, {'"': "&quot;"})


def quoteattr(value: object) -> str:
    """The value as an attribute, its quotes with it."""
    return saxutils.quoteattr(clean(value))
