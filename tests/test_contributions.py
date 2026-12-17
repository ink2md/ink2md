import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("contributions", ROOT / ".github/scripts/contributions.py")
review = module_from_spec(spec)
spec.loader.exec_module(review)


def comment(user, body):
    return {"user": {"id": user}, "body": body}


class ContributionTests(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.pr = {"user": {"id": 10}, "head": {"sha": self.sha}, "commits": 1}
        self.commit = {
            "author": {"id": 11, "type": "User"},
            "sha": self.sha,
            "commit": {"message": "Fix"},
        }
        self.comments = [
            comment(10, review.CLA),
            comment(11, review.CLA),
            comment(review.OWNER, "/approve #42 " + self.sha),
        ]

    def check(self):
        return review.evaluate(self.pr, [self.commit], self.comments, {"number": 42})

    def test_exact_agreement_and_approval(self):
        self.assertIn("> " + review.CLA, (ROOT / "CLA.md").read_text())
        self.assertIsNone(self.check())
        self.comments[-1]["user"]["id"] = 10
        self.assertIsNotNone(self.check())

    def test_stale_approval(self):
        self.pr["head"]["sha"] = self.commit["sha"] = "b" * 40
        self.assertIsNotNone(self.check())

    def test_missing_or_changed_statement(self):
        self.comments[1]["body"] += " except for this change"
        self.assertIsNotNone(self.check())
        self.comments.pop(1)
        self.assertIsNotNone(self.check())

    def test_coauthor_and_unlinked_author(self):
        self.commit["commit"]["message"] += "\nCo-authored-by: A <12+a@users.noreply.github.com>"
        self.assertIsNotNone(self.check())
        self.comments.append(comment(12, review.CLA))
        self.assertIsNone(self.check())
        self.commit["author"] = None
        self.assertIsNotNone(self.check())

    def test_owner_only_and_incomplete_list(self):
        self.pr["user"]["id"] = self.commit["author"]["id"] = review.OWNER
        self.assertIsNone(review.evaluate(self.pr, [self.commit], [], None))
        self.assertIsNotNone(review.evaluate(self.pr, [], [], None))

    def test_issue_required(self):
        for issue in (None, {"pull_request": {}}):
            self.assertIsNotNone(review.evaluate(self.pr, [self.commit], self.comments, issue))

    def test_pagination(self):
        with patch.object(review, "api", side_effect=[list(range(100)), [100]]):
            self.assertEqual(list(review.pages("/example")), list(range(101)))
