from app.core.security import (
    hash_password,
    verify_password,
)


def test_hash_password():
    password = "TestPassword123"
    hashed = hash_password(password)

    assert hashed != password


def test_correct_password():
    password = "TestPassword123"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_incorrect_password():
    password = "TestPassword123"
    hashed = hash_password(password)

    assert verify_password("WrongPassword", hashed) is False


def test_unique_hashes():
    password = "TestPassword123"

    hash1 = hash_password(password)
    hash2 = hash_password(password)

    assert hash1 != hash2