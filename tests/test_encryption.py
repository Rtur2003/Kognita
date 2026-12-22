import pytest

from kognita import database


def test_roundtrip_text():
    blob = database.encrypt_data("chrome.exe|Inbox")
    assert database.decrypt_data(blob) == "chrome.exe|Inbox"


def test_roundtrip_non_string_is_json():
    blob = database.encrypt_data({"app": "code.exe", "seconds": 42})
    assert database.decrypt_data(blob) == '{"app": "code.exe", "seconds": 42}'


@pytest.mark.skipif(not database.CRYPTO_AVAILABLE, reason="pycryptodomex not installed")
def test_ciphertext_is_not_plaintext_and_uses_a_random_iv():
    a = database.encrypt_data("same text")
    b = database.encrypt_data("same text")
    assert isinstance(a, bytes) and b"same text" not in a
    assert a != b


def test_plain_strings_pass_through_decrypt():
    assert database.decrypt_data("legacy plain row") == "legacy plain row"
