import ast
import unittest
from pathlib import Path


BOOTSTRAP = Path.home() / "Downloads" / "phase22_wordpress_oauth_bootstrap.py"
ALT_BOOTSTRAP = Path("D:/download/phase22_wordpress_oauth_bootstrap.py")


def locate_bootstrap():
    for candidate in (ALT_BOOTSTRAP, BOOTSTRAP):
        if candidate.exists():
            return candidate
    return None


class WordPressOAuthGlobalScopeContractTest(unittest.TestCase):
    def test_bootstrap_requests_global_scope_not_posts(self):
        path = locate_bootstrap()
        self.assertIsNotNone(path, "phase22_wordpress_oauth_bootstrap.py must exist in D:/download")
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)

        string_literals = [
            node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        ]

        self.assertIn(
            "global",
            string_literals,
            "OAuth bootstrap must explicitly request WordPress.com global scope",
        )

        suspicious_posts_scope = [
            value for value in string_literals
            if value.strip().lower() == "posts"
        ]
        self.assertFalse(
            suspicious_posts_scope,
            "OAuth bootstrap must not request posts-only scope for this WordPress.com publishing path",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
