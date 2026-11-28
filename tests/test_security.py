from app.core.security import hash_password, verify_password
import jwt

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

def test_password_is_hashed():
    password = "mypassword123"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$2")


def test_password_verification():
    password = "mypassword123"

    hashed = hash_password(password)

    assert verify_password(password, hashed) is True
    assert verify_password("wrongpassword", hashed) is False

def test_access_token_creation():
    token = create_access_token(user_id=15)

    assert isinstance(token, str)
    assert len(token) > 0


def test_access_token_decoding():
    token = create_access_token(user_id=15)

    payload = decode_access_token(token)

    assert payload["sub"] == "15"
    assert "iat" in payload
    assert "exp" in payload

def test_expired_access_token():
    token = create_access_token(
        user_id=15,
        expires_minutes=-1
    )

    try:
        decode_access_token(token)
        assert False, "Expired token should not be accepted"
    except jwt.ExpiredSignatureError:
        pass

def test_invalid_access_token():
    invalid_token = "this.is.not.a.valid.jwt"

    try:
        decode_access_token(invalid_token)
        assert False, "Invalid token should not be accepted"
    except jwt.InvalidTokenError:
        pass