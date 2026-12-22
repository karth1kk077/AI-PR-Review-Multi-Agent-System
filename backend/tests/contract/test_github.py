import unittest

from backend.app.github.client import GitHubClient, GitHubError, StaleRevision

RUN = {"repository": "test/repo", "repository_id": 11, "number": 4,
       "base_sha": "a" * 40, "head_sha": "b" * 40}


def metadata(*, count=1, head="b" * 40):
    return {"state": "open", "draft": False, "changed_files": count,
            "base": {"sha": "a" * 40, "repo": {"id": 11}}, "head": {"sha": head}}


class GitHubTests(unittest.TestCase):
    def test_changed_file_pagination_and_revision_checks(self):
        paths = []

        def call(method, path, token, body=None):
            paths.append(path)
            if "page=2" in path:
                return [{"filename": "last.py"}]
            if "/files" in path:
                return [{"filename": f"file{index}.py"} for index in range(100)]
            return metadata(count=101)

        files, limitations = GitHubClient("token", call).files(RUN, limit=120)
        self.assertEqual(len(files), 101)
        self.assertFalse(limitations)
        self.assertEqual(paths[0], paths[-1])

    def test_stale_head_after_fetch_is_rejected(self):
        results = iter([metadata(), [{"filename": "old.py"}], metadata(head="c" * 40)])
        with self.assertRaises(StaleRevision):
            GitHubClient("token", lambda *args: next(results)).files(RUN)

    def test_incomplete_results_are_reported(self):
        results = iter([metadata(count=2), [{"filename": "only.py"}], metadata(count=2)])
        files, limitations = GitHubClient("token", lambda *args: next(results)).files(RUN)
        self.assertEqual(len(files), 1)
        self.assertTrue(limitations)

    def test_rejects_repository_path_components(self):
        client = GitHubClient("token", lambda *args: self.fail("Unsafe request was sent"))
        with self.assertRaises(GitHubError):
            client.files({**RUN, "repository": "owner/.."})
