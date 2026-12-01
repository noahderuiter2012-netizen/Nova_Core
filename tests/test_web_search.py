import unittest

from web_search import (
    extract_search_query,
    format_search_context,
    should_search_web,
)


class WebSearchIntentTests(unittest.TestCase):
    def test_explicit_search_requests_are_detected(self):
        self.assertTrue(should_search_web("Search the web for the latest AI news"))
        self.assertTrue(should_search_web("Can you research renewable energy?"))

    def test_freshness_sensitive_questions_are_detected(self):
        self.assertTrue(should_search_web("What is the current version of Python?"))
        self.assertTrue(should_search_web("What happened today in Europe?"))
        self.assertTrue(should_search_web("What is the weather in Assen?"))

    def test_general_and_creative_messages_do_not_trigger_search(self):
        self.assertFalse(should_search_web("Help me design a fantasy kingdom"))
        self.assertFalse(should_search_web("Explain what photosynthesis is"))

    def test_search_prefix_is_removed(self):
        self.assertEqual(
            extract_search_query("Search the web for current AI news"),
            "current AI news",
        )

    def test_search_context_contains_numbered_source_and_url(self):
        context = format_search_context([{
            "title": "Example result",
            "url": "https://example.com/story",
            "snippet": "A short summary",
        }])
        self.assertIn("[1] Example result", context)
        self.assertIn("https://example.com/story", context)


if __name__ == "__main__":
    unittest.main()
