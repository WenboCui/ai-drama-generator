import pytest
from server.auth.jwt import create_access_token, verify_token
from server.auth.models import hash_password, verify_password


class TestPasswordHashing:
    def test_hash_and_verify(self):
        hashed = hash_password("mypassword")
        assert hashed != "mypassword"
        assert verify_password("mypassword", hashed)

    def test_wrong_password(self):
        hashed = hash_password("correct")
        assert not verify_password("wrong", hashed)


class TestJWT:
    def test_create_and_verify_token(self):
        token = create_access_token({"sub": "user123", "username": "alice"})
        payload = verify_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["username"] == "alice"

    def test_invalid_token(self):
        payload = verify_token("invalid.token.here")
        assert payload is None
