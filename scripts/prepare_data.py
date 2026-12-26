"""Build data/processed/{images.csv,urls.csv,paired.csv} with leakage-safe splits.

  --source phish360 --root <folder containing trainval/ and test/>
  --source zenodo   --root <extracted 'Phishing dataset V2.0.zip'> [--phishing-value X]
  --source smoke    (synthetic data, only to test the code)
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.common import dirs, seed_all  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from sklearn.model_selection import StratifiedGroupKFold  # noqa: E402

from app.preprocessing import image as image_pp  # noqa: E402
from app.preprocessing import url as url_pp  # noqa: E402

PHISH = {"phishing", "phish", "malicious"}
LEGIT = {"legitimate", "legit", "benign", "genuine"}


def from_phish360(root: Path):
    rows = []
    for d in sorted([*root.glob("trainval/*"), *root.glob("test/*")]):
        prefix = d.name[:1].upper()
        if not d.is_dir() or prefix not in "PL":
            continue
        url_files = sorted((d / "URL").glob("*"))
        shots = sorted((d / "SCREEN-SHOT").glob("*"))
        rows.append({"id": d.name, "label": int(prefix == "P"),
                     "url": url_files[0].read_text(errors="replace").strip() if url_files else "",
                     "image": str(shots[0].resolve()) if shots else ""})
    df = pd.DataFrame(rows)
    return df[df.image != ""].copy(), df[df.url != ""].copy(), True


def label_of(value, phishing_value):
    s = str(value).strip().lower()
    if phishing_value is not None:
        return int(s == phishing_value.lower())
    if s in PHISH:
        return 1
    if s in LEGIT:
        return 0
    raise SystemExit(f"Ambiguous label value {value!r}. Check the dataset notes, then pass --phishing-value.")


def from_zenodo(root: Path, phishing_value):
    shots = [p for p in root.rglob("*.png") if p.parent.name.lower() in PHISH | LEGIT]
    images = pd.DataFrame([{"id": f"{p.parent.name}/{p.stem}", "image": str(p.resolve()),
                            "label": int(p.parent.name.lower() in PHISH), "url": ""} for p in shots])
    urls, paired = [], False
    by_name = {p.name.lower(): str(p.resolve()) for p in shots}
    for csv in sorted(root.rglob("*.csv")):
        df = pd.read_csv(
            csv,
            sep=";",
            low_memory=False,
            encoding_errors="replace"
        )
        cols = {c.lower().strip(): c for c in df.columns}
        url_col = next((cols[c] for c in ("url", "urls", "website") if c in cols), None)
        lab_col = next((cols[c] for c in ("label", "class", "type", "status", "result") if c in cols), None)
        print(f"{csv.name}: columns={list(df.columns)[:12]} url={url_col} label={lab_col}")
        if not url_col or not lab_col:
            continue
        # Paired only if some column really names the screenshot files. Never pair by class or row order.
        img_col = next((c for c in df.columns if df[c].astype(str).str.lower()
                        .map(lambda s: Path(s).name in by_name).mean() > 0.5), None)
        for i, r in df.iterrows():
            urls.append({"id": f"{csv.stem}/{i}", "url": str(r[url_col]).strip(),
                         "label": label_of(r[lab_col], phishing_value),
                         "image": by_name.get(Path(str(r[img_col])).name.lower(), "") if img_col else ""})
        paired = paired or img_col is not None
    urls = pd.DataFrame(urls, columns=["id", "url", "label", "image"])
    return images, urls, paired


def make_smoke(folder: Path, n=160):
    rng = np.random.default_rng(0)
    for i in range(n):
        label = i % 2
        d = folder / ("trainval" if i < 130 else "test") / f"{'LP'[label]}{i:04d}_synthetic"
        (d / "URL").mkdir(parents=True, exist_ok=True)
        (d / "SCREEN-SHOT").mkdir(exist_ok=True)
        url = f"http://secure-login{i}.test/verify?id={i}" if label else f"https://site{i}.example{i}.com/about"
        (d / "URL" / "url.txt").write_text(url)
        arr = rng.integers(0, 90, (120, 160, 3), dtype="uint8")
        arr[..., label] += 120
        im = Image.fromarray(arr)
        ImageDraw.Draw(im).rectangle([20 + i % 90, 20 + i % 50, 60 + i % 90, 50 + i % 50], fill=(255, 255, 255))
        im.save(d / "SCREEN-SHOT" / "s.png")


def dhash(path):
    """(hash, is_blank). Blank captures are dropped: they carry no information."""
    with Image.open(path) as im:
        g = np.asarray(im.convert("L").resize((9, 8)), dtype=int)
    return "".join("1" if b else "0" for b in (g[:, 1:] > g[:, :-1]).ravel()), float(g.std()) < 2


def grouped_split(df: pd.DataFrame, keys, seed):
    """Union-find: rows sharing any key (domain, screenshot hash) stay in one split."""
    parent = list(range(len(df)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for key in keys:
        first = {}
        for i, v in enumerate(df[key]):
            if v:
                parent[find(i)] = find(first.setdefault(v, i))
    groups = np.array([find(i) for i in range(len(df))])
    folds = np.zeros(len(df), dtype=int)
    splitter = StratifiedGroupKFold(n_splits=20, shuffle=True, random_state=seed)
    for k, (_, idx) in enumerate(splitter.split(df, df.label, groups)):
        folds[idx] = k
    df["split"] = np.where(folds < 3, "test", np.where(folds < 6, "val", "train"))  # 70/15/15
    return df


def clean_images(df):
    out = []
    for r in df.to_dict("records"):
        try:
            r["dhash"], blank = dhash(r["image"])
            r["sha"] = hashlib.sha256(Path(r["image"]).read_bytes()).hexdigest()
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
        if not blank:
            out.append(r)
    out = pd.DataFrame(out)
    conflicting = out.groupby("sha").label.transform("nunique") > 1
    return out[~conflicting].drop_duplicates("sha")


def clean_urls(df):
    df = df.copy()

    def norm(u):
        try:
            return url_pp.normalise(u)
        except ValueError:
            return ""

    df["norm"] = df.url.map(norm)
    df = df[df.norm != ""]
    df = df[df.groupby("norm").label.transform("nunique") == 1].drop_duplicates("norm")
    df["domain"] = df.url.map(url_pp.registered_domain)
    return df


def shortcut_report(urls):
    """Accuracy of trivial rules on raw URLs. High values mean the collection method leaks the label."""
    low = urls.url.str.lower()
    rules = {"starts_https": low.str.startswith("https://"), "has_www": low.str.contains("//www.", regex=False),
             "no_path": low.str.match(r"^(https?://)?[^/?]+/?$")}
    return {k: float(max((v.astype(int) == urls.label).mean(), (v.astype(int) != urls.label).mean()))
            for k, v in rules.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["phish360", "zenodo", "smoke"], required=True)
    ap.add_argument("--root", type=Path)
    ap.add_argument("--phishing-value")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    seed_all(a.seed)
    d = dirs(a.source == "smoke")
    if a.source == "smoke":
        a.root = d["processed"].parent / "raw"
        make_smoke(a.root)
    images, urls, paired = (from_zenodo(a.root, a.phishing_value) if a.source == "zenodo"
                            else from_phish360(a.root))
    if images.empty:
        raise SystemExit(f"No screenshots found under {a.root}. Check the folder layout.")
    report = {"source": a.source, "raw_images": len(images), "raw_urls": len(urls), "paired": bool(paired)}
    if len(urls):
        report["url_shortcut_rule_accuracy"] = shortcut_report(urls)
    images = clean_images(images)
    urls = clean_urls(urls) if len(urls) else urls
    if paired:
        keep = images[["id", "image", "dhash"]] if a.source != "zenodo" else images[["image", "dhash"]]
        both = urls.merge(keep, on=["id", "image"] if "id" in keep else ["image"])
        both = grouped_split(both.drop_duplicates("image").reset_index(drop=True), ["domain", "dhash"], a.seed)
        # One split for every modality, so all models are compared on the same samples.
        tables = {"paired": both, "images": both, "urls": both}
    else:
        tables = {"images": grouped_split(images.reset_index(drop=True), ["dhash"], a.seed)}
        if len(urls):
            tables["urls"] = grouped_split(urls.reset_index(drop=True), ["domain"], a.seed)
    for old in d["processed"].glob("*.csv"):
        old.unlink()
    for name, t in tables.items():
        t.to_csv(d["processed"] / f"{name}.csv", index=False)
        report[name] = {s: {"phishing": int(g.label.sum()), "legitimate": int((g.label == 0).sum())}
                        for s, g in t.groupby("split")}
    (d["results"] / "dataset_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
