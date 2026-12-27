import copy
import unittest

from scripts.update_formula import FORMULA, parse_release, read_field, update_source


def fixture(version="20261215", checksum=None):
    if checksum is None:
        checksum = "b4351e7d29b9b0a706802a29e9006b0c617e06608d8d781d521d463c783bf46c"
    name = f"llvm-mingw-{version}-ucrt-macos-universal.tar.xz"
    return {
        "tag_name": version,
        "draft": False,
        "prerelease": False,
        "assets": [
            {
                "name": name,
                "browser_download_url": (
                    f"https://github.com/mstorsjo/llvm-mingw/releases/download/{version}/{name}"
                ),
                "digest": f"sha256:{checksum}",
            },
        ],
    }


class UpdaterTests(unittest.TestCase):
    # Use an immutable fixture, not the evolving installed formula version.
    source = (
        '  url "https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/'
        'llvm-mingw-20261215-ucrt-macos-universal.tar.xz"\n'
        '  version "20261215"\n'
        '  sha256 "b4351e7d29b9b0a706802a29e9006b0c617e06608d8d781d521d463c783bf46c"\n'
        '  keg_only "Preserve this line"\n'
    )

    def test_current(self):
        self.assertEqual(update_source(self.source, parse_release(fixture())), (self.source, False))

    def test_upgrade(self):
        release = parse_release(fixture("20261227", "a" * 64))
        source, changed = update_source(self.source, release)
        self.assertTrue(changed)
        self.assertEqual(read_field(source, "version"), release.version)
        self.assertEqual(read_field(source, "sha256"), release.sha256)
        self.assertEqual(read_field(source, "url"), release.url)
        self.assertIn('keg_only "Preserve this line"', source)

    def test_downgrade(self):
        with self.assertRaisesRegex(ValueError, "downgrade"):
            update_source(self.source, parse_release(fixture("20261202")))

    def test_changed_checksum(self):
        with self.assertRaisesRegex(ValueError, "Checksum changed"):
            update_source(self.source, parse_release(fixture(checksum="a" * 64)))

    def test_changed_url(self):
        source = self.source.replace("https://github.com", "https://example.org")
        with self.assertRaisesRegex(ValueError, "URL changed"):
            update_source(source, parse_release(fixture()))

    def test_unofficial_url(self):
        data = fixture()
        data["assets"][0]["browser_download_url"] = "https://example.org/file.tar.xz"
        with self.assertRaisesRegex(ValueError, "Unexpected download URL"):
            parse_release(data)

    def test_missing_digest(self):
        data = fixture()
        data["assets"][0]["digest"] = None
        with self.assertRaisesRegex(ValueError, "digest"):
            parse_release(data)

    def test_invalid_tag(self):
        with self.assertRaises(ValueError):
            parse_release(fixture("nightly"))

    def test_prerelease(self):
        data = fixture()
        data["prerelease"] = True
        with self.assertRaisesRegex(ValueError, "prerelease"):
            parse_release(data)

    def test_duplicate_asset(self):
        data = fixture()
        data["assets"].append(copy.deepcopy(data["assets"][0]))
        with self.assertRaisesRegex(ValueError, "exactly one"):
            parse_release(data)

    def test_formula_has_required_fields(self):
        text = FORMULA.read_text()
        version = read_field(text, "version")
        checksum = read_field(text, "sha256")
        release = parse_release(fixture(version, checksum))
        self.assertEqual(update_source(text, release), (text, False))


if __name__ == "__main__":
    unittest.main()
