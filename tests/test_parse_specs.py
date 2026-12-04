"""Parser tests. Most of these are real titles that broke an earlier version."""
import pytest

from src.parse_specs import (
    has_5g,
    is_tablet,
    model_key,
    parse_battery_mah,
    parse_ram_storage,
    parse_screen_inches,
)


@pytest.mark.parametrize("title,ram,storage", [
    ("itel S24 (128GB ROM + 8GB RAM) 5000mAh", 8, 128),
    ("XIAOMI Redmi 15 6.9'' 8GBRAM/256GB ROM Android 15", 8, 256),
    ("XIAOMI Redmi 13C 4G Lte (Global Version) (256GB + 8GB)", 8, 256),
    ("Samsung Galaxy S23 Ultra - 512GB ROM, 12GB RAM - AI Smartphone - 5G", 12, 512),
    ("Vivo Y19s - 6.68\",6GB/128GB,50/0.08MP+5MP,4G,5000mAh-Black", 6, 128),
    ("Samsung Galaxy S20 Plus 5G (128GB - 12GB) - Black", 12, 128),
    ("itel A100 6.75'' IP65 5000mah 128+4GB -Shadow Titanium", 4, 128),
    ("Vivo MAMBA CERTIFIED Y93s 6G+128G 6.2'' 13MP", 6, 128),
    ("itel S25 Ultra 6.78\" AMOLED 256+8 4G Android-Black", 8, 256),
    ("FreeYond F9S 6,52\" 2 Go De Ram/64 Go De Rom Android 12, Noir", 2, 64),
    ("Samsung Galaxy S25 Ultra Dual SIM - 12GB - 1TB - 5G - Titanium Black", 12, 1024),
    ("Samsung Galaxy A07 6.7\" 4GB RAM/ 64GB ROM Android 15", 4, 64),
])
def test_ram_and_storage(title, ram, storage):
    assert parse_ram_storage(title) == (ram, storage)


@pytest.mark.parametrize("title", [
    "Samsung Galaxy S20 5G - 6.2\" 128GB/8GB, Single Sim - Black",
    "Samsung Galaxy A15 - 6.5\" (256GB/8GB) 4G Dual SIM, 5000mAh - Black",
])
def test_network_generation_is_not_capacity(title):
    """'4G' and '5G' are networks. An earlier version read them as 4GB/5GB RAM."""
    ram, _ = parse_ram_storage(title)
    assert ram == 8


def test_camera_megapixels_are_not_memory():
    """'(50/8)MP' once contributed an 8 that was mistaken for 8GB of RAM."""
    ram, storage = parse_ram_storage("Tecno Camon 30 6.78\" (50/8)MP + 32MP, 256GB ROM + 8GB RAM")
    assert (ram, storage) == (8, 256)


def test_storage_never_smaller_than_ram():
    ram, storage = parse_ram_storage("Samsung Galaxy S23 - 256GB/8GB")
    assert storage > ram


def test_missing_specs_return_none():
    assert parse_ram_storage("Nokia 3310 classic") == (None, None)
    assert parse_ram_storage("") == (None, None)
    assert parse_ram_storage(None) == (None, None)


@pytest.mark.parametrize("title,inches", [
    ("XIAOMI REDMI A5 - 6.88\" 4GB RAM + 128GB ROM", 6.88),
    ("FreeYond F9S 6,52\" 2 Go De Ram", 6.52),
])
def test_screen(title, inches):
    assert parse_screen_inches(title) == inches


def test_screen_rejects_implausible_values():
    """A leading digit means a larger number: '55.5 inch' is a TV, not a 5.5in phone."""
    assert parse_screen_inches("Samsung 55.5 inch TV") is None


def test_battery():
    assert parse_battery_mah("Tecno Spark 40 - 5200mAh - Gray") == 5200
    assert parse_battery_mah("no battery stated") is None


def test_5g_flag():
    assert has_5g("Samsung Galaxy A56 5G 6.7\"") == 1
    assert has_5g("Samsung Galaxy A15 4G Dual SIM") == 0
    assert has_5g("phone with 5GB RAM") == 0


def test_tablet_flag():
    assert is_tablet("Samsung Galaxy Tab A9 8.7\"") == 1
    assert is_tablet("Samsung Galaxy A56 5G") == 0


def test_model_key_groups_colour_variants_together():
    a = model_key("Samsung", "Samsung Galaxy A56 5G 6.7\" 8GB RAM 256GB ROM - Awesome LightGray")
    b = model_key("Samsung", "Samsung Galaxy A56 5G 6.7\" 8GB RAM 256GB ROM - Black")
    assert a == b


def test_model_key_separates_different_handsets():
    assert model_key("Samsung", "Samsung Galaxy A56 5G 256GB") != \
           model_key("Samsung", "Samsung Galaxy S25 Ultra 512GB")
