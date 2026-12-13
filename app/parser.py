"""Turn Instagram's liked-posts JSON into clean, searchable records."""
import json
import re
import unicodedata
from dataclasses import dataclass

from app.config import MAX_REELS

SMALL_CAPS = str.maketrans("ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢ", "abcdefghijklmnopqrstuvwyz")
INSTAGRAM_URL = re.compile(r"https://(www\.)?instagram\.com/(reel|reels|p|tv)/[A-Za-z0-9_-]+/?")


class BadExport(ValueError):
    """The upload is not a usable Instagram export."""


@dataclass
class Reel:
    url: str
    caption: str
    username: str
    name: str
    hashtags: list
    music: str
    timestamp: int
    extra: str

    def text(self):
        """Everything searchable about this reel."""
        parts = [self.username, self.name, self.caption, " ".join(self.hashtags), self.music, self.extra]
        return normalize(" ".join(p for p in parts if p))


def fix_text(value):
    """Instagram writes UTF-8 bytes as separate characters. Undo that."""
    if not isinstance(value, str):
        return ""
    try:
        value = value.encode("latin-1").decode("utf-8")
    except UnicodeError:
        pass  # already correct
    return value.encode("utf-8", "replace").decode("utf-8")  # drop broken surrogates


def normalize(text):
    """Make stylised letters match plain typing."""
    return unicodedata.normalize("NFKC", text).translate(SMALL_CAPS).casefold()


def _walk(node, section, found):
    if isinstance(node, list):
        for child in node:
            _walk(child, section, found)
        return
    if not isinstance(node, dict):
        return

    section = fix_text(node.get("title")).lower() or section

    if "label" in node and "value" in node:
        label, value = fix_text(node["label"]).lower(), fix_text(node["value"])
        if label in ("url", "caption"):
            found.setdefault(label, value)
        elif value:
            found["extra"].append(value)

    children = node.get("dict")
    if isinstance(children, list):
        fields = {
            fix_text(c["label"]).lower(): fix_text(c.get("value"))
            for c in children if isinstance(c, dict) and "label" in c
        }
        if not fields:
            _walk(children, section, found)  # only a wrapper, go deeper
        elif "username" in fields or section == "owner":
            found.setdefault("username", fields.get("username", ""))
            found.setdefault("name", fields.get("name", ""))
        elif "music" in section or "audio" in section:
            found["music"].extend(v for k, v in fields.items() if k != "url" and v)
        elif "name" in fields and section in ("", "hashtags"):
            found["hashtags"].append(fields["name"])
        else:
            _walk(children, section, found)

    _walk(node.get("label_values"), section, found)


def _parse_entry(entry):
    found = {"extra": [], "music": [], "hashtags": []}
    _walk(entry, "", found)

    url = found.get("url", "")
    if not INSTAGRAM_URL.match(url):
        return None  # never turn an unknown link into a clickable one

    caption = found.get("caption", "")
    tags = found["hashtags"] + re.findall(r"#(\w[^\s#]*)", caption)
    timestamp = entry.get("timestamp")
    return Reel(
        url=url,
        caption=caption[:3000],
        username=found.get("username", "")[:100],
        name=found.get("name", "")[:100],
        hashtags=list(dict.fromkeys(tags))[:50],
        music=" - ".join(found["music"])[:200],
        timestamp=timestamp if isinstance(timestamp, int) else 0,
        extra=" ".join(found["extra"])[:500],
    )


def parse_export(raw):
    try:
        data = json.loads(raw)
        if not isinstance(data, list):
            raise BadExport("Expected a list of liked posts.")
        if len(data) > MAX_REELS:
            raise BadExport(f"Too many entries (limit {MAX_REELS}).")
        reels = [r for r in (_parse_entry(e) for e in data if isinstance(e, dict)) if r]
    except BadExport:
        raise
    except (ValueError, RecursionError):
        raise BadExport("That file is not valid JSON.")
    if not reels:
        raise BadExport("No Instagram reels found in that file.")
    return reels
