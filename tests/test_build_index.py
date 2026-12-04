import csv
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.build_index import load_index, write_site


class BuildIndexTest(unittest.TestCase):
    def make_zip(self, rows):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        csv_path = root / "BGMOPEN1.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["營業地址", "統一編號", "總機構統一編號", "營業人名稱", "資本額"])
            writer.writerow(["01-DEC-26", "", "", "", ""])
            writer.writerows(rows)
        archive = root / "BGMOPEN1.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
            zipped.write(csv_path, csv_path.name)
        return temp, archive

    def test_only_public_id_and_name_are_published(self):
        temp, archive = self.make_zip([
            ["私人地址不應輸出", "12345678", "", "範例股份有限公司", "5000000"],
            ["另一地址", "87654321", "", "測試商行", "100000"],
        ])
        self.addCleanup(temp.cleanup)
        partitions, dataset_date = load_index(archive)
        with tempfile.TemporaryDirectory() as output:
            write_site(partitions, Path(output), "test-source", dataset_date)
            published = json.loads((Path(output) / "data" / "123.json").read_text(encoding="utf-8"))
            self.assertEqual(published, {"12345678": "範例股份有限公司"})
            all_text = "".join(path.read_text(encoding="utf-8") for path in Path(output).rglob("*.json"))
            self.assertNotIn("私人地址", all_text)
            self.assertNotIn("5000000", all_text)

    def test_conflicting_names_fail_closed(self):
        temp, archive = self.make_zip([
            ["A", "12345678", "", "名稱甲", "1"],
            ["B", "12345678", "", "名稱乙", "1"],
        ])
        self.addCleanup(temp.cleanup)
        with self.assertRaisesRegex(ValueError, "Conflicting official names"):
            load_index(archive)


if __name__ == "__main__":
    unittest.main()
