"""DIP switch decoding and current parsing."""
import pytest

from custom_components.openwallbox.const import DIP_A, DIP_B, decode_max_current, load_management, parse_amp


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


def dip(a: str, b: str = "00000") -> dict:
    return {f"Group{g}": {f"n{i}": bit == "1" for i, bit in enumerate(bits, 1)} for g, bits in (("A", a), ("B", b))}


def test_load_management_off():
    assert load_management(dip("00000"), {}) == {
        "state": "off", "dip_group_a": "00000", "dip_group_b": "00000", "building_limit": 0.0,
    }


def test_load_management_with_own_coils():
    found = load_management(dip("10001", "10100"), {"turns_ratio": 3000, "max_current": 100})
    assert found == {
        "state": "custom", "dip_group_a": "10001", "dip_group_b": "10100",
        "turns_ratio": 3000, "rated_current": 100, "building_limit": 16.0,
    }
    assert load_management(dip("10000"), None)["state"] == "custom"


@pytest.mark.parametrize(("a", "b"), [("01010", "00000"), ("00000", "11111")])
def test_unknown_switches_are_invalid(a, b):
    assert load_management(dip(a, b), {}) == {"state": "invalid", "dip_group_a": a, "dip_group_b": b}


@pytest.mark.parametrize("answer", [None, [], {}, {"GroupB": {"n1": 1}}, {"GroupA": None, "GroupB": {}}])
def test_load_management_unknown(answer):
    assert load_management(answer, {}) is None


def test_every_known_coil_passes_the_check_of_the_wallbox():
    assert len(DIP_A) == 10 and len(DIP_B) == 27
    assert all(rated * 2 ** 0.5 / ratio <= 0.1 for _, ratio, rated in filter(None, DIP_A.values()) if ratio)
