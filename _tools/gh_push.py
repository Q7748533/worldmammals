import base64, json, os, subprocess, sys, urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "worldmammals-build/1.0"
REPO = "Q7748533/worldmammals"
ROOT = r"D:\雷达\mammal"
TOKEN = open(os.path.join(os.environ["TEMP"], "gh_cred.txt"), "rb").read().decode("utf-8-sig").strip()


def gh(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    r = urllib.request.Request("https://api.github.com" + path, data=data, method=method, headers={
        "Authorization": "Bearer " + TOKEN,
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": UA})
    try:
        return json.loads(OP.open(r, timeout=120).read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return {"__error": e.code, "body": body[:400]}


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8").stdout


def iso(epoch_tz):
    """'1764588000 +0800' -> '2026-12-01T17:20:00+08:00'"""
    ts, tz = epoch_tz.split()
    import datetime
    dt = datetime.datetime.fromtimestamp(int(ts), datetime.timezone(
        datetime.timedelta(hours=int(tz[:3]), minutes=int(tz[3:]) * (1 if tz[0] == "+" else -1))))
    return dt.isoformat()


LOCAL = git("rev-parse", "HEAD").strip()
remote = gh("GET", "/repos/%s/git/ref/heads/main" % REPO)
BASE = remote["object"]["sha"]
print("remote main:", BASE)
print("local  HEAD:", LOCAL)

commits = git("rev-list", "--reverse", "%s..%s" % (BASE, LOCAL)).split()
print("commits to push:", len(commits))

for sha in commits:
    raw = git("cat-file", "-p", sha)
    head, _, message = raw.partition("\n\n")
    meta = {}
    for line in head.splitlines():
        if line.startswith("tree "):
            meta["tree"] = line[5:]
        elif line.startswith("parent "):
            meta.setdefault("parents", []).append(line[7:])
        elif line.startswith("author "):
            meta["author"] = line[7:]
        elif line.startswith("committer "):
            meta["committer"] = line[10:]

    changed = []
    for line in git("diff-tree", "--no-commit-id", "--name-status", "-r", sha).splitlines():
        parts = line.split("\t")
        status, path = parts[0], parts[-1]
        changed.append((status[0], path))

    entries = []
    for status, path in changed:
        if status == "D":
            entries.append({"path": path, "mode": "100644", "type": "blob", "sha": None})
            continue
        info = git("ls-tree", sha, "--", path).split()
        mode, bsha = info[0], info[2]
        # the blob as git stores it, not the CRLF version in the working tree
        content = subprocess.run(["git", "cat-file", "blob", bsha], cwd=ROOT,
                                 capture_output=True).stdout
        blob = gh("POST", "/repos/%s/git/blobs" % REPO,
                  {"content": base64.b64encode(content).decode(), "encoding": "base64"})
        if "sha" not in blob or blob["sha"] != bsha:
            print("blob failed for", path, json.dumps(blob)[:300])
            sys.exit(1)
        entries.append({"path": path, "mode": mode, "type": "blob", "sha": bsha})

    parent = (meta.get("parents") or [BASE])[0]
    base_tree = git("rev-parse", parent + "^{tree}").strip()
    tree = gh("POST", "/repos/%s/git/trees" % REPO,
              {"base_tree": base_tree, "tree": entries})
    if tree.get("sha") != meta["tree"]:
        print("  tree failed:", json.dumps(tree)[:400])
        sys.exit(1)

    name, mail = meta["author"].rsplit(" <", 1)
    mail, when = mail.split("> ", 1)
    cname, cmail = meta["committer"].rsplit(" <", 1)
    cmail, cwhen = cmail.split("> ", 1)

    commit = gh("POST", "/repos/%s/git/commits" % REPO, {
        "message": message,
        "tree": meta["tree"],
        "parents": meta.get("parents", [BASE]),
        "author": {"name": name, "email": mail, "date": iso(when)},
        "committer": {"name": cname, "email": cmail, "date": iso(cwhen)},
    })
    print("  commit %s -> api %s  %s" % (sha[:7], (commit.get("sha") or "")[:7],
                                         "MATCH" if commit.get("sha") == sha else "DIFF"))
    if commit.get("sha") != sha:
        print("   ", json.dumps(commit)[:400])
        sys.exit(1)

upd = gh("PATCH", "/repos/%s/git/refs/heads/main" % REPO, {"sha": LOCAL, "force": False})
print("update ref:", "OK" if upd.get("object", {}).get("sha") == LOCAL else json.dumps(upd)[:300])
