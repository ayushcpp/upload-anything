import ipaddress

from upload_anything.network import build_url, get_lan_ip


def test_get_lan_ip_returns_a_valid_ipv4_address() -> None:
    assert ipaddress.ip_address(get_lan_ip()).version == 4


def test_build_url() -> None:
    assert build_url("192.168.1.20", 8000) == "http://192.168.1.20:8000"
