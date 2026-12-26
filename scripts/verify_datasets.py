"""Audit the raw datasets you placed under data/raw. Read-only, no network.

    python scripts/verify_datasets.py --raw data/raw --out results/metrics/dataset_audit.json

Expected layout
    data/raw/phish360/{trainval,test}/<ID>_<class>/{Label,URL,RAW-HTML,SCREEN-SHOT}/<file>
    data/raw/phiusiil/PhiUSIIL_Phishing_URL_Dataset.csv
    data/raw/phish-iris/{train,val}/<class>/<image>
The Phish360 and Phish-IRIS layouts come from a third-party repository; if your
copy differs, the report shows zero samples and this script must be adapted.
HTML files are never opened.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import tldextract
from PIL import Image

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
# Bundled suffix list only: no download. Private suffixes keep a.github.io != b.github.io.
EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), include_psl_private_domains=True)


def split_url(url: str):
    url = url.strip()
    return urlsplit(url if "://" in url else "http://" + url)


def registered_domain(url: str) -> str:
    try:
        host = split_url(url).hostname or ""
    except ValueError:
        return ""
    ext = EXTRACT(host)
    return f"{ext.domain}.{ext.suffix}" if ext.suffix else host


def shape_flags(url: str) -> dict:
    try:
        parts = split_url(url)
        host, path, query = parts.hostname or "", parts.path, parts.query
    except ValueError:
        host, path, query = "", "", ""
    https = url.strip().lower().startswith("https://")
    www = host.startswith("www.")
    bare = path in ("", "/") and not query
    return {"https": https, "www": www, "no_path": bare, "https_www_no_path": https and www and bare}


def url_shortcut_audit(urls, labels) -> dict:
    """Share of each class with a surface property, and the accuracy of that one rule."""
    flags = pd.DataFrame([shape_flags(u) for u in urls])
    y = pd.Series(list(labels), dtype=int)  # 1 = phishing
    out = {}
    for name in flags:
        col = flags[name].astype(int)
        acc = float((col == y).mean())
        out[name] = {
            "share_phishing": float(col[y == 1].mean()) if (y == 1).any() else None,
            "share_legitimate": float(col[y == 0].mean()) if (y == 0).any() else None,
            "best_single_rule_accuracy": max(acc, 1 - acc),
        }
    return out


def first_file(folder: Path):
    files = sorted(p for p in folder.glob("*") if p.is_file()) if folder.is_dir() else []
    return files[0] if files else None


def dhash(path: Path):
    try:
        with Image.open(path) as im:
            px = im.convert("L").resize((9, 8)).tobytes()
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    bits = "".join("1" if px[r * 9 + c] > px[r * 9 + c + 1] else "0" for r in range(8) for c in range(8))
    return f"{int(bits, 2):016x}"


def audit_phish360(root: Path) -> dict:
    rows, unknown = [], 0
    for split in ("trainval", "test"):
        for sample in sorted((root / split).glob("*")):
            if not sample.is_dir():
                continue
            prefix = sample.name[:1].upper()  # Pxxxx_brand / Lxxxx_legitimate
            if prefix not in ("P", "L"):
                unknown += 1
                continue
            url_file = first_file(sample / "URL")
            url = url_file.read_text(encoding="utf-8", errors="replace").strip() if url_file else ""
            shot = first_file(sample / "SCREEN-SHOT")
            rows.append({
                "split": split, "label": int(prefix == "P"), "url": url,
                "domain": registered_domain(url) if url else "",
                "sha": hashlib.sha256(shot.read_bytes()).hexdigest() if shot else None,
                "dhash": dhash(shot) if shot else None,
            })
    if not rows:
        return {"samples": 0, "unrecognised_folders": unknown}
    df = pd.DataFrame(rows)
    with_url = df[df.url != ""]
    by_split = defaultdict(set)
    for r in with_url.itertuples():
        by_split[r.split].add(r.domain)
    return {
        "samples": len(df),
        "unrecognised_folders": unknown,
        "class_counts": {"phishing": int(df.label.sum()), "legitimate": int((df.label == 0).sum())},
        "split_counts": dict(Counter(df.split)),
        "missing_url": int((df.url == "").sum()),
        "missing_or_unreadable_screenshot": int(df.dhash.isna().sum()),
        "duplicate_urls": int(with_url.url.duplicated().sum()),
        "duplicate_screenshot_files": int(df.sha.dropna().duplicated().sum()),
        "duplicate_screenshot_dhash": int(df.dhash.dropna().duplicated().sum()),
        "domains_in_both_official_splits": len(by_split["trainval"] & by_split["test"]),
        "domains_with_both_labels": int((with_url.groupby("domain").label.nunique() > 1).sum()),
        "url_shortcuts": url_shortcut_audit(with_url.url, with_url.label),
    }


def audit_phiusiil(csv: Path) -> dict:
    df = pd.read_csv(csv, usecols=lambda c: c.strip().lstrip("\ufeff") in {"URL", "label"})
    df.columns = [c.strip().lstrip("\ufeff") for c in df.columns]
    missing = int(df.URL.isna().sum())
    df = df.dropna()
    y = 1 - df.label.astype(int)  # source encodes 1 = legitimate; we use 1 = phishing
    return {
        "samples": len(df),
        "class_counts": {"phishing": int(y.sum()), "legitimate": int((y == 0).sum())},
        "missing_url": missing,
        "duplicate_urls": int(df.URL.duplicated().sum()),
        "unique_registered_domains": int(df.URL.map(registered_domain).nunique()),
        "url_shortcuts": url_shortcut_audit(df.URL, y),
    }


def audit_phish_iris(root: Path) -> dict:
    counts, hashes = {}, []
    for split in ("train", "val"):
        files = [p for p in (root / split).rglob("*") if p.suffix.lower() in IMAGE_EXT]
        counts[split] = dict(Counter(p.parent.name for p in files))
        hashes += [h for h in map(dhash, files) if h]
    return {
        "samples": sum(sum(c.values()) for c in counts.values()),
        "class_counts": counts,
        "duplicate_screenshot_dhash": len(hashes) - len(set(hashes)),
    }


def run(raw: Path) -> dict:
    targets = {
        "phish360": (raw / "phish360", audit_phish360),
        "phiusiil": (raw / "phiusiil" / "PhiUSIIL_Phishing_URL_Dataset.csv", audit_phiusiil),
        "phish-iris": (raw / "phish-iris", audit_phish_iris),
    }
    return {name: fn(path) if path.exists() else {"status": "not found", "expected": str(path)}
            for name, (path, fn) in targets.items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, default=Path("data/raw"))
    ap.add_argument("--out", type=Path, default=Path("results/metrics/dataset_audit.json"))
    args = ap.parse_args()
    report = run(args.raw)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
