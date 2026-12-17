"""Retrieve public Atom metadata by validated arXiv identifier on explicit request."""

import hashlib
import re
import urllib.request
import xml.etree.ElementTree as ET

from .agents import NoRedirect
from .store import database, item


def arxiv(ident):
    if not re.fullmatch(r"[0-9]{4}\.[0-9]{4,5}(?:v[1-9][0-9]*)?", ident):
        raise ValueError("use a modern numeric arXiv identifier")
    url = "https://export.arxiv.org/api/query?id_list=" + ident
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(url, timeout=10) as response:
        raw = response.read(250001)
    if len(raw) > 250000 or b"<!DOCTYPE" in raw.upper():
        raise ValueError("unsupported metadata response")
    ns = "{http://www.w3.org/2005/Atom}"
    entry = ET.fromstring(raw).find(ns + "entry")
    if entry is None:
        raise ValueError("no matching arXiv record")
    returned = entry.findtext(ns + "id", "").split("/")[-1]
    if returned != ident and not re.fullmatch(
        re.escape(ident) + r"v[1-9][0-9]*", returned
    ):
        raise ValueError("arXiv returned a different record")
    title = " ".join(entry.findtext(ns + "title", "").split())
    body = {
        "abstract": entry.findtext(ns + "summary", ""),
        "authors": [a.findtext(ns + "name", "") for a in entry.findall(ns + "author")],
        "response_sha256": hashlib.sha256(raw).hexdigest(),
    }
    with database() as db:
        return item(db, "paper", title, body, "https://arxiv.org/abs/" + returned)
