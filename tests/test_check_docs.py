import unittest

from scripts.check_docs import BLANK, compare_ids, find_leaks


class CheckDocsTest(unittest.TestCase):
    def test_finds_secret_shapes(self):
        samples = (
            "-----BEGIN RSA PRIVATE KEY-----",
            "-----BEGIN OPENSSH PRIVATE KEY-----",
            "AKIA" + "A" * 16,
            "AIza" + "a" * 35,
            "AQ." + "b" * 30,
            "ghp_" + "c" * 36,
        )
        for sample in samples:
            with self.subTest(sample=sample[:12]):
                self.assertEqual(len(find_leaks("a.md", f"값: {sample}")), 1)

    def test_finds_current_key_value(self):
        self.assertEqual(len(find_leaks("a.md", "key is s3cret-value", key="s3cret-value")), 1)

    def test_finds_only_my_public_ip(self):
        self.assertEqual(len(find_leaks("a.md", "|  Source |  8.8.8.8/32  |")), 1)
        self.assertEqual(len(find_leaks("a.md", "Last login: Thu Dec 31 from 8.8.8.8")), 1)
        for line in ("Source <MY_IP>/32", "203.0.113.10/32", "172.31.12.40/32", "PublicIp 8.8.8.8"):
            with self.subTest(line=line):
                self.assertEqual(find_leaks("a.md", line), [])

    def test_blank_marks_in_guide_text_are_ignored(self):
        self.assertEqual(len(BLANK.findall("`⏳`는 빈칸이라는 뜻입니다. | ⏳ `i-` |")), 1)

    def test_checklist_ids_must_exist_in_run_log(self):
        instance, volume = "i-" + "0a" * 8 + "1", "vol-" + "0b" * 8 + "2"
        self.assertEqual(compare_ids(f"{instance} {volume}", f"{instance} {volume}"), [])
        self.assertEqual(len(compare_ids(instance, f"{instance} {volume}")), 1)


if __name__ == "__main__":
    unittest.main()
