"""URL features. The SAME code is used for training and by the API."""
import ipaddress
import math
import re
from collections import Counter
from urllib.parse import urlsplit

import numpy as np
import tldextract

EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), include_psl_private_domains=True)
KEYWORDS = ("login", "signin", "verify", "secure", "account", "update", "confirm",
            "bank", "password", "wallet", "webscr", "invoice", "support", "auth")
# feature name -> plain-language label (shown in the UI)
FEATURES = {
    "url_length": "URL length", "host_length": "Domain length", "path_length": "Path length",
    "query_length": "Query length", "n_subdomains": "Number of subdomains", "n_dots": "Dots",
    "n_hyphens": "Hyphens", "n_at": "@ symbols", "n_digits": "Digits", "digit_ratio": "Share of digits",
    "n_special": "Special characters", "is_ip": "IP address as host", "has_port": "Explicit port",
    "n_params": "Query parameters", "n_keywords": "Suspicious keywords",
    "host_entropy": "Domain randomness", "is_punycode": "Punycode domain", "path_depth": "Path depth",
}
NAMES = list(FEATURES)
MAX_URL_LENGTH = 4096


def normalise(url: str) -> str:
    """Validate, then drop scheme and www. (they leak the data source, see methodology)."""
    url = (url or "").strip()
    if not url or len(url) > MAX_URL_LENGTH or any(c.isspace() for c in url):
        raise ValueError("Enter a single URL without spaces (at most 4096 characters).")
    url = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://", "", url)
    url = re.sub(r"^www\.", "", url, flags=re.I)
    host = urlsplit("//" + url).hostname  # raises ValueError on malformed IPv6
    if not host or ("." not in host and ":" not in host):
        raise ValueError("This does not look like a web address.")
    return url.rstrip("/")


def registered_domain(url: str) -> str:
    try:
        host = urlsplit("//" + normalise(url)).hostname or ""
    except ValueError:
        return ""
    ext = EXTRACT(host)
    return f"{ext.domain}.{ext.suffix}" if ext.suffix else host


def features(url: str) -> dict:
    u = normalise(url)
    p = urlsplit("//" + u)
    host = p.hostname or ""
    try:
        ipaddress.ip_address(host)
        is_ip = 1
    except ValueError:
        is_ip = 0
    try:
        has_port = int(p.port is not None)
    except ValueError:
        has_port = 1
    ext = EXTRACT(host)
    counts = Counter(host)
    entropy = -sum(c / len(host) * math.log2(c / len(host)) for c in counts.values())
    digits = sum(c.isdigit() for c in u)
    low = u.lower()
    values = [
        len(u), len(host), len(p.path), len(p.query),
        0 if is_ip or not ext.subdomain else len(ext.subdomain.split(".")),
        u.count("."), u.count("-"), u.count("@"), digits, digits / len(u),
        sum(not c.isalnum() and c not in "./-" for c in u), is_ip, has_port,
        len([q for q in p.query.split("&") if q]), sum(k in low for k in KEYWORDS),
        entropy, int("xn--" in host), len([s for s in p.path.split("/") if s]),
    ]
    return dict(zip(NAMES, map(float, values)))


def vector(url: str) -> np.ndarray:
    return np.array(list(features(url).values()), dtype="float32")
