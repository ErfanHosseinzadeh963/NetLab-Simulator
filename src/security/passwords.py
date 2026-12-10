import base64
import hashlib
import hmac
import secrets


ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 600_000
SALT_SIZE = 16


def hash_password(password: str) -> str:
    if not isinstance(password, str):
        raise TypeError("Password must be a string.")

    salt = secrets.token_bytes(SALT_SIZE)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS,
    )

    salt_text = base64.urlsafe_b64encode(salt).decode("ascii")
    digest_text = base64.urlsafe_b64encode(digest).decode("ascii")

    return f"{ALGORITHM}${ITERATIONS}${salt_text}${digest_text}"


def verify_password(password: str, stored_value: str | None) -> bool:
    if not isinstance(password, str) or not stored_value:
        return False

    if stored_value.startswith(f"{ALGORITHM}$"):
        try:
            algorithm, iterations, salt_text, digest_text = stored_value.split("$")

            if algorithm != ALGORITHM:
                return False

            salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
            expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))

            actual = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt,
                int(iterations),
            )

            return hmac.compare_digest(actual, expected)

        except (ValueError, TypeError):
            return False

    # Compatibility with older SHA-256 VTY secrets.
    if len(stored_value) == 64:
        try:
            int(stored_value, 16)
            legacy_hash = hashlib.sha256(
                password.encode("utf-8")
            ).hexdigest()
            return hmac.compare_digest(legacy_hash, stored_value)
        except ValueError:
            pass

    # Compatibility with old plaintext configurations.
    return hmac.compare_digest(password, stored_value)


def is_hashed(value: str | None) -> bool:
    return bool(value and value.startswith(f"{ALGORITHM}$"))
