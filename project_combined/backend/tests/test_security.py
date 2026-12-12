from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
    verify_token_type,
    TokenType,
)


def test_password_hash_roundtrip():
    hashed = hash_password("Sup3rSecret!")
    assert verify_password("Sup3rSecret!", hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_roundtrip():
    token = create_access_token("user-123", role="admin")
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "admin"
    assert verify_token_type(payload, TokenType.ACCESS)
