import os
import tempfile
import unittest

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.services.giveaway_service import clean_title
from app.services.platforms import extract_platforms


class CleanTitleTests(unittest.TestCase):
    def test_claim_prefix_and_for_free_suffix(self):
        self.assertEqual(clean_title("Claim Foo Bar for Free"), "Foo Bar")
        self.assertEqual(clean_title("Grab Bar (PS5, PS4) for Free "), "Bar")
        self.assertEqual(clean_title("Foo (Steam) for Free"), "Foo")

    def test_trailing_noise(self):
        self.assertEqual(clean_title("Foo - Free to keep"), "Foo")
        self.assertEqual(clean_title("Foo: PC Game"), "Foo")
        self.assertEqual(clean_title("Foo | Giveaway"), "Foo")
        self.assertEqual(clean_title("Hades (Epic Games Store) Giveaway"), "Hades")

    def test_platform_suffixes_are_stripped_repeatedly(self):
        self.assertEqual(clean_title("Download Baz (Xbox One) (Steam)"), "Baz")

    def test_non_platform_parentheses_are_kept(self):
        self.assertEqual(clean_title("Foo (Remastered)"), "Foo (Remastered)")
        self.assertEqual(clean_title("Free Guy"), "Free Guy")

    def test_pc_suffix_is_not_recognised_as_platform(self):
        # Quirk: "pc" is not part of _PLATFORM_DETECT, so "(PC, Steam)" stays.
        self.assertEqual(clean_title("Get Hades (PC, Steam)"), "Hades (PC, Steam)")


class ExtractPlatformsTests(unittest.TestCase):
    def test_api_platforms_and_title_suffix_are_merged_and_ordered(self):
        self.assertEqual(
            extract_platforms("PC, Steam, Epic Games Store", "Foo (PS5, Xbox Series X/S)"),
            ["PC", "PS5", "Xbox Series X/S", "Steam", "Epic Games Store"],
        )

    def test_aliases(self):
        self.assertEqual(extract_platforms("Android, iOS", "x"), ["Android", "iOS"])
        self.assertEqual(
            extract_platforms("DRM-Free, Mobile, Foo, Stove", ""),
            ["PC", "Android", "Stove"],
        )
        self.assertEqual(
            extract_platforms("PC", "Foo (Switch) (Oculus)"),
            ["PC", "Nintendo Switch", "VR"],
        )

    def test_empty(self):
        self.assertEqual(extract_platforms("", ""), [])


if __name__ == "__main__":
    unittest.main()
