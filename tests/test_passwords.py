import hashlib

from src.security.passwords import (
    hash_password,
    is_hashed,
    verify_password,
)


def test_password_is_hashed():
    hashed = hash_password("Test123")
    assert is_hashed(hashed)
    assert hashed != "Test123"


def test_correct_password_is_accepted():
    hashed = hash_password("Test123")
    assert verify_password("Test123", hashed)


def test_wrong_password_is_rejected():
    hashed = hash_password("Test123")
    assert not verify_password("Wrong123", hashed)


def test_legacy_plaintext_password_is_supported():
    assert verify_password("OldPassword", "OldPassword")


def test_legacy_sha256_password_is_supported():
    password = "OldPassword"
    old_hash = hashlib.sha256(password.encode()).hexdigest()

    assert verify_password(password, old_hash)


def test_different_hashes_are_generated_for_same_password():
    first = hash_password("Test123")
    second = hash_password("Test123")

    assert first != second
    assert verify_password("Test123", first)
    assert verify_password("Test123", second)
