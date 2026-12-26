import numpy as np
import pytest

from app.preprocessing import image, url


def test_scheme_and_www_do_not_change_features():
    a, b = url.features("https://www.example.com/a"), url.features("example.com/a")
    assert a == b


def test_url_features():
    f = url.features("http://192.168.1.2:8080/login?x=1&y=2")
    assert f["is_ip"] == 1 and f["has_port"] == 1 and f["n_params"] == 2 and f["n_keywords"] == 1
    assert url.vector("a.b.example.com").shape == (len(url.NAMES),)


@pytest.mark.parametrize("bad", ["", "hello", "http://[bad", "a b.com", "x" * 5000 + ".com"])
def test_invalid_urls(bad):
    with pytest.raises(ValueError):
        url.features(bad)


def test_image_letterbox(png):
    a = image.load(png)
    assert a.shape == (224, 224, 3) and a.dtype == np.uint8 and a[0, 0].sum() == 0


def test_corrupt_image():
    with pytest.raises(ValueError):
        image.load(b"nope")
