import unittest

from src.citation_service import ResearchNote, dedupe_citations


class CitationDecisionTest(unittest.TestCase):
    def test_one_source_becomes_one_citation_and_keeps_title(self):
        notes = [
            ResearchNote("b-1", "maintenance", "short", "HTTPS://example.org/a/"),
            ResearchNote("b-1", "inspection", "longer inspection excerpt", "https://example.org/a", "Inspection notice"),
        ]
        result = dedupe_citations(notes)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].title, "Inspection notice")


if __name__ == "__main__":
    unittest.main()
