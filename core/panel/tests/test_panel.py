import json
import unittest
from dataclasses import replace

from ironsquad_panel.authz import is_allowed
from ironsquad_panel.config import Config
from ironsquad_panel.render import page
from ironsquad_panel.sources import parse_actions


class AuthzTest(unittest.TestCase):
    def test_fail_closed_without_allow_list(self):
        self.assertFalse(is_allowed("a@example.com", replace(Config(), allowed_emails=[], allowed_domains=[])))

    def test_email_and_domain(self):
        cfg = replace(Config(), allowed_emails=["a@example.com"], allowed_domains=["corp.example"])
        self.assertTrue(is_allowed("A@Example.com", cfg))
        self.assertTrue(is_allowed("b@corp.example", cfg))
        self.assertFalse(is_allowed("b@evil.example", cfg))
        self.assertFalse(is_allowed("b@corp.example.evil", cfg))
        self.assertFalse(is_allowed(None, cfg))
        self.assertFalse(is_allowed("no-at-sign", cfg))


class ActionsTest(unittest.TestCase):
    def test_parse_skips_invalid_and_normalizes(self):
        raw = json.dumps({"actions": [
            {"id": "1", "title": "Approve apply", "kind": "apply", "priority": "high"},
            {"id": "2", "title": "x", "kind": "weird", "priority": "urgent"},
            {"title": "no id"}, "not-a-dict"]})
        acts = parse_actions(raw)
        self.assertEqual([a.id for a in acts], ["1", "2"])
        self.assertEqual((acts[1].kind, acts[1].priority), ("info", "medium"))

    def test_render_escapes(self):
        acts = parse_actions(json.dumps({"actions": [{"id": "1", "title": "<script>x</script>"}]}))
        html = page("T", "u@example.com", acts, [])
        self.assertNotIn("<script>x", html)
        self.assertIn("&lt;script&gt;", html)


if __name__ == "__main__":
    unittest.main()
