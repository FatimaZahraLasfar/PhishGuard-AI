"""Tests on tiny synthetic fixtures (not research data)."""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import verify_datasets as v  # noqa: E402


def make(root, split, name, url, shade):
    d = root / "phish360" / split / name
    (d / "URL").mkdir(parents=True)
    (d / "SCREEN-SHOT").mkdir()
    (d / "URL" / "url.txt").write_text(url)
    Image.new("RGB", (32, 24), (shade, shade, shade)).save(d / "SCREEN-SHOT" / "s.png")


def test_private_suffix_keeps_hosted_sites_apart():
    assert v.registered_domain("https://a.github.io/x") != v.registered_domain("https://b.github.io/x")
    assert v.registered_domain("login.example.co.uk/a") == "example.co.uk"


def test_phish360_audit(tmp_path):
    make(tmp_path, "trainval", "L0001_legitimate", "https://www.example.com", 10)
    make(tmp_path, "trainval", "P0001_brand", "http://bad.test/login", 20)
    make(tmp_path, "test", "P0002_brand", "http://bad.test/login", 20)
    r = v.run(tmp_path)["phish360"]
    assert r["class_counts"] == {"phishing": 2, "legitimate": 1}
    assert r["duplicate_urls"] == 1
    assert r["duplicate_screenshot_files"] == 1
    assert r["domains_in_both_official_splits"] == 1
    assert r["url_shortcuts"]["https_www_no_path"]["best_single_rule_accuracy"] == 1.0


def test_phiusiil_label_is_flipped(tmp_path):
    d = tmp_path / "phiusiil"
    d.mkdir()
    (d / "PhiUSIIL_Phishing_URL_Dataset.csv").write_text(
        "URL,label\nhttps://www.a.com,1\nhttp://b.test/x,0\nhttp://c.test/y,0\n")
    r = v.run(tmp_path)["phiusiil"]
    assert r["class_counts"] == {"phishing": 2, "legitimate": 1}


def test_missing_datasets_are_reported(tmp_path):
    assert all(x["status"] == "not found" for x in v.run(tmp_path).values())
