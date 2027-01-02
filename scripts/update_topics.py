"""Refresh only the topic index in the profile README using GitHub CLI."""

import json
import subprocess
from collections import defaultdict
from pathlib import Path

OWNER = "nicodolas"
README = Path(__file__).resolve().parents[1] / "README.md"
START = "<!-- topics:start -->"
END = "<!-- topics:end -->"


def public_repositories():
    endpoint = f"users/{OWNER}/repos?type=owner&per_page=100&sort=full_name"
    data = subprocess.check_output(["gh", "api", "--paginate", "--slurp", endpoint])
    return [repo for page in json.loads(data) for repo in page]


def update_readme(markdown, repositories):
    if markdown.count(START) != 1 or markdown.count(END) != 1:
        raise ValueError("Expected one pair of topic markers in README.md")
    before, rest = markdown.split(START)
    _, after = rest.split(END)

    groups = defaultdict(set)
    for repo in repositories:
        name = repo["name"]
        if repo["private"] is not False or name.lower() == OWNER:
            continue
        for topic in repo["topics"]:
            groups[topic].add(name)

    lines = [START]
    if groups:
        lines.extend(["<details>", "  <summary>Browse projects by topic</summary>", ""])
        for topic, names in sorted(groups.items()):
            lines.extend([f"**`{topic}`**", ""])
            for name in sorted(names, key=str.casefold):
                lines.append(f"- [{name}](https://github.com/{OWNER}/{name})")
            lines.append("")
        lines.append("</details>")
    lines.append(END)
    return before + "\n".join(lines) + after


if __name__ == "__main__":
    original = README.read_text(encoding="utf-8")
    updated = update_readme(original, public_repositories())
    if updated != original:
        README.write_text(updated, encoding="utf-8")
