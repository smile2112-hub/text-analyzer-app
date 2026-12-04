from uuid import uuid4

from app.core.security import create_access_token, get_token_user_id, hash_password, verify_password


def test_password_hash_uses_a_unique_salt_and_verifies_password():
    first_hash = hash_password("a-long-test-password")
    second_hash = hash_password("a-long-test-password")

    assert first_hash != second_hash
    assert verify_password("a-long-test-password", first_hash)
    assert not verify_password("a-different-password", first_hash)


def test_signed_token_contains_the_expected_user():
    user_id = uuid4()

    token = create_access_token(user_id)

    assert get_token_user_id(token) == user_id
    assert get_token_user_id("not-a-jwt") is None


def test_malformed_password_hash_is_rejected():
    assert not verify_password("a-long-test-password", "invalid-hash")
