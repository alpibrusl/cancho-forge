#!/usr/bin/env python3
"""A stand-in for cancho-fetch built for api.github.com: a test double for tests/conformance/company_pr.sh, never product logic.

Usage: stub_fetch.py STATE_DIR [fetch flags...] METHOD PATH   (the body, for post, on standard input)

It answers the endpoints `forge company pr`'s worker uses by keeping a REAL bare git repository as GitHub's side
(STATE_DIR/remote.git), so blob, tree and commit ids are git's own and the worker's tree check is a real one. It
prints a fetch.v1 envelope, as fetch does. STATE_DIR/log gets one line per request (`METHOD PATH [max-request]`),
STATE_DIR/commits.log the author of each commit made, STATE_DIR/pulls.json the pull requests. STATE_DIR/knobs.json
bends answers for the refusal cases:
  {"status": {"<method> <path prefix>": [status, times]},   answer that status (times: how often, -1 always)
   "refuse": "<method> <path prefix>",                       fetch refuses (fetch.timeout, exit 8)
   "garbage": "<method> <path prefix>",                      not an envelope
   "tree_sha": "<40 hex>"}                                   the tree POST answers this id
"""
import base64
import json
import os
import subprocess
import sys
import tempfile

state = sys.argv[1]
args = sys.argv[2:]
method, path = args[-2], args[-1]
flags = args[:-2]
remote = os.path.join(state, "remote.git")


def load(name, default):
    try:
        with open(os.path.join(state, name)) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(name, value):
    with open(os.path.join(state, name), "w") as f:
        json.dump(value, f)


def git(*a, inp=None, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(["git", "-C", remote] + list(a), input=inp, capture_output=True, env=e)
    return r.returncode, r.stdout


def envelope(status, body):
    print(json.dumps({"ok": True, "command": "fetch", "schema": "fetch.v1",
                      "data": {"status": status, "headers": {}, "body": json.dumps(body) + "\n", "credentialed": True}}))
    sys.exit(0)


body_in = sys.stdin.buffer.read() if "--body-stdin" in flags else b""
with open(os.path.join(state, "log"), "a") as f:
    f.write("%s %s%s\n" % (method, path, " max-request" if "--max-request-bytes" in flags else ""))

knobs = load("knobs.json", {})
key = method + " " + path
for prefix, (status, times) in list(knobs.get("status", {}).items()):
    if key.startswith(prefix) and times != 0:
        knobs["status"][prefix] = [status, times - 1 if times > 0 else times]
        save("knobs.json", knobs)
        envelope(status, {"message": "a status the test asked for"})
if "refuse" in knobs and key.startswith(knobs["refuse"]):
    print(json.dumps({"ok": False, "command": "fetch", "schema": "fetch.v1",
                      "error": {"rule": "fetch.timeout", "message": "the deadline passed"}}))
    sys.exit(8)
if "garbage" in knobs and key.startswith(knobs["garbage"]):
    print("this is not an envelope")
    sys.exit(0)

parts = path.split("?")[0].split("/")
# /repos/O/N/...
if len(parts) < 5 or parts[1] != "repos":
    envelope(404, {"message": "Not Found"})
owner, name, rest = parts[2], parts[3], parts[4:]
req = json.loads(body_in) if body_in else {}

if method == "get" and rest[:3] == ["git", "ref", "heads"]:
    ref = "refs/heads/" + "/".join(rest[3:])
    rc, out = git("rev-parse", "--verify", "--quiet", ref)
    if rc != 0:
        envelope(404, {"message": "Not Found"})
    envelope(200, {"ref": ref, "object": {"sha": out.decode().strip(), "type": "commit"}})

if method == "get" and rest[:2] == ["git", "commits"] and len(rest) == 3:
    rc, out = git("cat-file", "-p", rest[2])
    if rc != 0:
        envelope(404, {"message": "Not Found"})
    tree, parents = None, []
    for line in out.decode().split("\n"):
        if line.startswith("tree "):
            tree = line[5:]
        elif line.startswith("parent "):
            parents.append({"sha": line[7:]})
        elif line == "":
            break
    envelope(200, {"sha": rest[2], "tree": {"sha": tree}, "parents": parents})

if method == "post" and rest == ["git", "blobs"]:
    data = base64.b64decode(req["content"])
    rc, out = git("hash-object", "-w", "--stdin", inp=data)
    envelope(201, {"sha": out.decode().strip()})

if method == "post" and rest == ["git", "trees"]:
    save("tree.json", req)
    with tempfile.TemporaryDirectory() as d:
        env = {"GIT_INDEX_FILE": os.path.join(d, "index")}
        rc1, _ = git("read-tree", req["base_tree"], env=env)
        info = "".join("%s %s\t%s\n" % ((("0", "0" * 40) if e["sha"] is None else (e["mode"], e["sha"])) + (e["path"],)) for e in req["tree"])
        rc2, _ = git("update-index", "--index-info", inp=info.encode(), env=env)
        rc, out = git("write-tree", env=env)
        if rc1 or rc2 or rc:
            envelope(500, {"message": "the stand-in could not make the tree"})
    sha = knobs.get("tree_sha", out.decode().strip())
    envelope(201, {"sha": sha, "tree": []})

if method == "post" and rest == ["git", "commits"]:
    a = req["author"]
    env = {"GIT_AUTHOR_NAME": a["name"], "GIT_AUTHOR_EMAIL": a["email"], "GIT_COMMITTER_NAME": a["name"], "GIT_COMMITTER_EMAIL": a["email"]}
    cmd = ["commit-tree", req["tree"]]
    for p in req["parents"]:
        cmd += ["-p", p]
    rc, out = git(*cmd, inp=req["message"].encode(), env=env)
    with open(os.path.join(state, "commits.log"), "a") as f:
        f.write("%s <%s>\n" % (a["name"], a["email"]))
    envelope(201, {"sha": out.decode().strip()})

if method == "post" and rest == ["git", "refs"]:
    rc, out = git("rev-parse", "--verify", "--quiet", req["ref"])
    if rc == 0:
        envelope(422, {"message": "Reference already exists"})
    git("update-ref", req["ref"], req["sha"])
    envelope(201, {"ref": req["ref"], "object": {"sha": req["sha"]}})

if rest == ["pulls"]:
    pulls = load("pulls.json", [])
    if method == "get":
        query = dict(q.split("=", 1) for q in path.split("?", 1)[1].split("&"))
        head = query["head"].split(":", 1)[1]
        envelope(200, [p for p in pulls if p["head"] == head])
    rc, out = git("rev-parse", "--verify", "--quiet", "refs/heads/" + req["head"])
    if rc != 0:
        envelope(422, {"message": "Validation Failed"})
    n = len(pulls) + 1
    pr = {"number": n, "html_url": "https://github.com/%s/%s/pull/%d" % (owner, name, n),
          "title": req["title"], "head": req["head"], "base": req["base"], "body": req["body"]}
    pulls.append(pr)
    save("pulls.json", pulls)
    envelope(201, pr)

envelope(404, {"message": "Not Found"})
