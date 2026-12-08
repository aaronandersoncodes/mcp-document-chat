import pytest

from tools.math import add


def test_add():
    assert add(2, 3) == 5
    assert add(0.1, 0.2) == pytest.approx(0.3)
