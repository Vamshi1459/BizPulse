from pathlib import Path

from django.core.management.utils import get_random_secret_key


def ensure_dev_secret(path: Path) -> bool:
    """Create a local-only Django secret without overwriting an existing key."""
    try:
        with path.open("x", encoding="utf-8") as handle:
            handle.write(get_random_secret_key() + "\n")
        return True
    except FileExistsError:
        return False


if __name__ == "__main__":
    secret_path = Path(__file__).resolve().parents[1] / ".dev-secret-key"
    created = ensure_dev_secret(secret_path)
    print("Created local development key." if created else "Local development key already exists.")

