"""AMA-96: post comparison tables to Jira.

`pipeline compare ... --jira AMA-37` comments the whole table on AMA-37 and, on each of its subtasks, the rows of
the systems named in parentheses at the end of the subtask title: "R3 · BAAI/bge-m3 (dense-bge-m3)", or a family
with a wildcard, "R1 · Syllable analyzer (bm25-syllable*)". Each member posts with their own token: JIRA_EMAIL and
JIRA_API_TOKEN from the environment or the repository's .env file.
"""
from __future__ import annotations

import base64
import fnmatch
import json
import re
import urllib.parse
import urllib.request

from .llm import api_key

SITE = "https://nguyentd06.atlassian.net"
RESULTS = "https://github.com/nguyen150406/ai-maintenance-assistant/tree/main/eval/results/"


def request(method: str, path: str, body: dict | None = None) -> dict:
    email, token = api_key("JIRA_EMAIL"), api_key("JIRA_API_TOKEN")
    if not (email and token):
        raise SystemExit("set JIRA_EMAIL and JIRA_API_TOKEN in .env to post to Jira")
    auth = base64.b64encode(f"{email}:{token}".encode()).decode()
    req = urllib.request.Request(SITE + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json",
                                          "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def wiki(lines: list[str]) -> str:
    """The markdown of `compare` as Jira wiki markup; brackets are escaped so the CIs do not become links."""
    out = []
    for i, line in enumerate(lines):
        if line.startswith("|---"):
            continue
        line = line.replace("[", "\\[").replace("]", "\\]")
        if line.startswith("## "):
            line = "h4. " + line[3:]
        elif line.startswith("# "):
            line = "h3. " + line[2:]
        elif line.startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("|---"):
            line = "||" + "||".join(c.strip() for c in line.strip().strip("|").split("|")) + "||"
        out.append(line)
    return "\n".join(out)


def post(issue: str, lines: list[str], rows: dict[str, str], experiment: str, send=None) -> list[str]:
    """Comment `lines` on `issue`, and on each subtask the rows (system name -> table line) its title names.

    `lines` starts like compare's output: title, blank, note, blank, table header, separator. Returns the issues
    commented on."""
    send = send or request
    link = f"\n\nResult files: {RESULTS}{experiment}"
    send("POST", f"/rest/api/2/issue/{issue}/comment", {"body": wiki(lines) + link})
    posted = [issue]
    jql = urllib.parse.quote(f"parent = {issue}")
    for sub in send("GET", f"/rest/api/3/search/jql?jql={jql}&fields=summary&maxResults=200")["issues"]:
        patterns = re.findall(r"\(([^()\s]+)\)\s*$", sub["fields"]["summary"])
        mine = [line for name, line in rows.items() if any(fnmatch.fnmatchcase(name, p) for p in patterns)]
        if mine:
            send("POST", f"/rest/api/2/issue/{sub['key']}/comment", {"body": wiki(lines[:6] + mine) + link})
            posted.append(sub["key"])
    return posted
