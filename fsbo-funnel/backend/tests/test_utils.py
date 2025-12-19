from backend.app.utils import normalize_address, phone_digits


def test_normalize_address_collapses_whitespace_and_abbrev():
    result = normalize_address("123 Main Street.", city="Austin", state="TX", zip_code="78701")
    assert result == "123 MAIN ST AUSTIN TX 78701"


def test_phone_digits():
    assert phone_digits("(555) 111-2222") == "5551112222"
    assert phone_digits("") is None
