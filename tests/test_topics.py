"""Exercise the generated block without making GitHub requests."""

import json
import unittest
from unittest.mock import patch

from scripts.update_topics import public_repositories, update_readme


TEMPLATE = """Intro
<!-- topics:start -->
<!-- topics:end -->
Footer
"""


def repository(name, *topics, private=False):
    return {"name": name, "topics": list(topics), "private": private}


class TopicTests(unittest.TestCase):
    @patch("scripts.update_topics.subprocess.check_output")
    def test_reads_all_public_api_pages(self, gh):
        first = repository("First", "odoo")
        last = repository("Last", "odoo")
        gh.return_value = json.dumps([[first], [last]]).encode()
        self.assertEqual(public_repositories(), [first, last])
        command = gh.call_args.args[0]
        self.assertIn("--paginate", command)
        self.assertIn("--slurp", command)

    def test_groups_all_topics_without_duplicates(self):
        repos = [
            repository("Stock", "odoo", "odoo"),
            repository("addons", "python", "odoo"),
            repository("untagged"),
        ]
        result = update_readme(TEMPLATE, repos)
        odoo, python = result.split("`python`")
        self.assertIn("`odoo`", odoo)
        self.assertEqual(result.count("[Stock]"), 1)
        self.assertLess(odoo.index("[addons]"), odoo.index("[Stock]"))
        self.assertIn("[addons](https://github.com/nicodolas/addons)", python)
        self.assertNotIn("Stock", python)
        self.assertNotIn("untagged", result)
        self.assertEqual(result, update_readme(result, reversed(repos)))

    def test_private_repositories_and_profile_are_not_published(self):
        repos = [
            repository("secret", "odoo", private=True),
            repository("nicodolas", "profile"),
        ]
        self.assertEqual(update_readme(TEMPLATE, repos), TEMPLATE)

    def test_removing_last_topic_hides_section_and_preserves_surrounding_text(self):
        before = update_readme(TEMPLATE, [repository("add_on", "odoo")])
        self.assertIn("[add_on]", before)
        self.assertEqual(update_readme(before, [repository("add_on")]), TEMPLATE)

    def test_missing_duplicate_or_reversed_markers_are_rejected(self):
        invalid = ["Intro", TEMPLATE * 2, "<!-- topics:end -->\n<!-- topics:start -->"]
        for readme in invalid:
            with self.subTest(readme=readme), self.assertRaises(ValueError):
                update_readme(readme, [])

    def test_missing_topics_does_not_silently_clear_existing_groups(self):
        with self.assertRaises(KeyError):
            update_readme(TEMPLATE, [{"name": "app", "private": False}])
