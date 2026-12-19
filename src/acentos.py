"""Recupera os acentos dos resumos copiados do site do INPI (UTF-8 lido como Windows-1252)."""
import re


def _byte(c):
    try:
        return c.encode("cp1252")
    except UnicodeEncodeError:
        return c.encode("latin-1")


def corrige(s):
    if not re.search("Ã[\x80-\xbf\u0152-\u2122 ]|Â[\x80-\xbf\u0152-\u2122]", s):
        return s
    s = s.replace("Ã  ", "Ã\xa0 ")
    s = re.sub(r"Ã (?=\S)", "Ã\xa0 ", s)
    try:
        return b"".join(_byte(c) for c in s).decode("utf-8", errors="replace")
    except UnicodeEncodeError:
        return s
