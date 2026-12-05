import unittest
from app.url_extract import extract_urls

class URLExtractionTests(unittest.TestCase):
    def test_arbitrary_notes_and_duplicate_suppression(self):
        text='Facebook (https://facebook.com/person). Instagram: www.instagram.com/name, plus https://facebook.com/person\nweb: example.org/about'
        self.assertEqual(extract_urls(text),[
            "https://facebook.com/person","https://www.instagram.com/name","https://example.org/about"
        ])
    def test_html_attributes_entities_and_punctuation(self):
        self.assertEqual(extract_urls('<a href="https://example.com/?a=1&amp;b=2">Profile</a>'),
                         ["https://example.com/?a=1&b=2"])
        self.assertEqual(extract_urls("https://example.org/path)."),["https://example.org/path"])
    def test_non_web_text_and_invalid_scheme(self):
        self.assertEqual(extract_urls("This has no links or dates 12.04.2026"),[])
        self.assertEqual(extract_urls("ftp://files.example.org"),["https://files.example.org"])
    def test_preserves_distinct_paths(self):
        self.assertEqual(extract_urls("example.com/a example.com/b example.com/a"),
                         ["https://example.com/a","https://example.com/b"])

if __name__=="__main__":
    unittest.main()
