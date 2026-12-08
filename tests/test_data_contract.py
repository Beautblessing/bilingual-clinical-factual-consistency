from __future__ import annotations

import csv
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PreparedDataContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        path = ROOT / "data" / "processed" / "xnli_bilingual_sample.csv"
        with path.open(encoding="utf-8") as handle:
            cls.rows = list(csv.DictReader(handle))

    def test_expected_balanced_counts(self) -> None:
        counts = Counter((r["split"], r["language"], r["label"]) for r in self.rows)
        for language in ("en", "es"):
            for label in ("entailment", "neutral", "contradiction"):
                self.assertEqual(counts[("train", language, label)], 540)
                self.assertEqual(counts[("dev", language, label)], 60)

    def test_groups_never_cross_splits_and_are_bilingual(self) -> None:
        splits = defaultdict(set)
        languages = defaultdict(set)
        for row in self.rows:
            group = row["original_pair_group_id"]
            splits[group].add(row["split"])
            languages[group].add(row["language"])
        self.assertTrue(all(len(value) == 1 for value in splits.values()))
        self.assertTrue(all(value == {"en", "es"} for value in languages.values()))

    def test_exact_normalized_pairs_never_cross_splits(self) -> None:
        splits = defaultdict(set)
        for row in self.rows:
            splits[row["normalized_pair_sha256"]].add(row["split"])
        self.assertTrue(all(len(value) == 1 for value in splits.values()))

    def test_clinical_candidates_are_unlabeled(self) -> None:
        path = ROOT / "data" / "processed" / "clinical_candidate_sample.csv"
        with path.open(encoding="utf-8") as handle:
            candidates = list(csv.DictReader(handle))
        self.assertEqual(len(candidates), 75)
        self.assertTrue(all(not row["nli_label"] for row in candidates))
        self.assertTrue(all(row["review_status"] == "UNREVIEWED_NOT_GOLD" for row in candidates))


if __name__ == "__main__":
    unittest.main()
