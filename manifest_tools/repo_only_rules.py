"""Checks a repo-only manifest (version.x-connectable: false): kept in the catalog, never imported or regenerated.

The socket0-api importer reads only manifests marked 'x-maturity: alpha', and the Nango generator rewrites only
those. A repo-only manifest must not carry that mark, so neither tool can pick it up or drop its marker.
"""


def repo_only_problems(manifest: dict) -> list[str]:
    """Returns the problems of the repo-only marker and of the keys that need it."""
    version = manifest.get("version") or {}
    repo_only = version.get("x-connectable") is False
    problems = []
    if repo_only and version.get("x-maturity") == "alpha":
        problems.append("version.x-maturity: a repo-only manifest (x-connectable: false) must not be 'alpha'; "
                        "the importer and the generator read alpha manifests")
    if "x-token-url-discovery" in version and not repo_only:
        problems.append("version.x-token-url-discovery: the relay cannot discover a token address yet; "
                        "only a repo-only manifest (x-connectable: false) may use it")
    return problems
