import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import rehearsal_launcher as launcher


class LauncherTest(unittest.TestCase):
    published = "2027-01-01T01:02:03Z"

    def test_only_stable_floor_enables_dispatch(self):
        stable = dict(tag_name="v8.2.9", draft=False, prerelease=False, published_at=self.published)
        for change in (dict(draft=True), dict(prerelease=True), dict(tag_name="v8.3.0"), dict(published_at=None)):
            self.assertIsNone(launcher.publication([[stable | change]]))
        self.assertEqual(launcher.publication([[], [stable]]), self.published)
        for event in ("schedule", "workflow_dispatch"):
            self.assertFalse(launcher.launch(event, None))
        self.assertTrue(launcher.launch("workflow_dispatch", self.published))

    @patch.object(launcher, "api", return_value={"object": {"sha": "a" * 40}})
    def test_scheduled_retry_requires_actual_rehearsal(self, unused_api):
        for status, conclusion, rehearsal, expected in (
            ("in_progress", None, None, False), ("completed", "failure", None, True),
            ("completed", "success", "skipped", True), ("completed", "success", "success", False),
        ):
            run = dict(event="workflow_dispatch", status=status, conclusion=conclusion, id=17, run_attempt=2)
            with self.subTest(status=status, conclusion=conclusion, rehearsal=rehearsal), patch.object(
                launcher, "pages", side_effect=[[{"workflow_runs": [run]}], [{"jobs": [{"name": "rehearsal", "conclusion": rehearsal}]}]]
            ) as requests:
                self.assertEqual(launcher.launch("schedule", self.published), expected)
                query = parse_qs(urlsplit(requests.call_args_list[0].args[0]).query)
                self.assertEqual((query["head_sha"], query["branch"], query["created"]),
                                 (["a" * 40], [launcher.BRANCH], [">=" + self.published]))
