import pytest

from tests.pae.world import World, build_world


@pytest.fixture(autouse=True)
def protected_media(settings, tmp_path):
    """Les images envoyées vont dans un dossier temporaire, jamais dans var/."""
    settings.STORAGES = {
        **settings.STORAGES,
        "protected": {"BACKEND": "django.core.files.storage.FileSystemStorage", "OPTIONS": {"location": str(tmp_path)}},
    }
    return tmp_path


@pytest.fixture
def world(promo) -> World:
    return build_world(promo)
