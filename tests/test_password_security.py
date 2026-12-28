import pytest
from pydantic import ValidationError

from app.core.security import (
    BCRYPT_MAX_PASSWORD_BYTES,
    hash_password,
    verify_password,
)
from app.schemas.schemas import LoginRequest, UserCreate


def test_hash_password_and_verify_password():
    password = "test-password-123"
    hashed = hash_password(password)

    assert hashed.startswith("$2b$")
    assert verify_password(password, hashed)


def test_incorrect_password_does_not_verify():
    hashed = hash_password("correct-password")

    assert not verify_password("incorrect-password", hashed)


def test_password_rejects_more_than_72_utf8_bytes():
    password = "é" * 37
    assert len(password.encode("utf-8")) > BCRYPT_MAX_PASSWORD_BYTES

    with pytest.raises(ValueError, match="72-byte limit"):
        hash_password(password)


def test_password_verification_rejects_long_password():
    hashed = hash_password("short-password")

    with pytest.raises(ValueError, match="72-byte limit"):
        verify_password("é" * 37, hashed)


def test_exact_72_utf8_bytes_are_accepted():
    password = "é" * 36
    assert len(password.encode("utf-8")) == BCRYPT_MAX_PASSWORD_BYTES
    assert verify_password(password, hash_password(password))


def test_request_schema_returns_validation_error_for_long_password():
    with pytest.raises(ValidationError, match="72-byte limit"):
        LoginRequest(phone="9800000000", password="é" * 37)

    with pytest.raises(ValidationError, match="72-byte limit"):
        UserCreate(
            name="Test User",
            phone="9800000000",
            password="é" * 37,
            role="teacher",
        )
