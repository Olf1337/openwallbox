"""DIP switch decoding and current parsing."""
import pytest

from custom_components.openwallbox.const import decode_max_current, parse_amp


@pytest.mark.parametrize("group", ["GroupB", "groupB", "B"])
@pytest.mark.parametrize("prefix", ["n", ""])
def test_decode_dip_key_variants(group, prefix):
    switches = {f"{prefix}{i}": bit for i, bit in enumerate((1, 0, 1, 0, 0), 1)}
    assert decode_max_current({group: switches}) == ("10 A", "10 A", "16 A")


@pytest.mark.parametrize("dip", [None, [], {}, {"GroupB": None}])
def test_decode_dip_missing(dip):
    assert decode_max_current(dip) is None


def test_decode_dip_unknown_combination():
    assert decode_max_current({"B": {str(i): 1 for i in range(1, 6)}}) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("16 A", 16.0), ("0,5 A", 0.5), (0.24, 0.24), (0, 0.0),
     ("INVALID", None), ("", None), ("abc", None), (None, None)],
)
def test_parse_amp(raw, expected):
    assert parse_amp(raw) == expected
