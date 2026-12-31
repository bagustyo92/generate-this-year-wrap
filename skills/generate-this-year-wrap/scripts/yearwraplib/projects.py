"""Turn chat folders into projects, propose a work/personal split, count the user's own commits."""
import datetime as dt
import hashlib
import os
import re
import subprocess

WORK, PERSONAL = "work", "personal"
_WORKTREES = [
    re.compile(r"^(?P<root>.*/orca/workspaces)/(?P<repo>[^/]+)"),
    re.compile(r"^(?P<root>.*/\.cursor/worktrees)/(?P<repo>[^/]+)"),
    re.compile(r"^(?P<root>.*/conductor/workspaces)/(?P<repo>[^/]+)"),
]
_INNER_WORKTREE = re.compile(r"^(?P<repo>.*?)/(?:\.claude/worktrees|\.worktrees)/")
_FREE_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com", "icloud.com",
              "me.com", "proton.me", "protonmail.com", "gmx.com", "aol.com", "ymail.com", "yahoo.co.id",
              "users.noreply.github.com", "users.noreply.gitlab.com"}
_PERSONAL_WORDS = {"personal", "private", "pribadi", "hobby", "hobbies", "side", "sideproject", "learn",
                   "learning", "playground", "belajar"}
_WORK_WORDS = {"work", "works", "kerja", "kerjaan", "kantor", "office", "company", "client", "clients", "job"}
_PLAIN_FOLDERS = {"documents", "desktop", "downloads", "projects", "project", "code", "src", "repos", "repo", "dev",
                  "www", "git", "github", "workspace", "workspaces", "users", "home", "go", "sites"}


def git(repo, *args, timeout=60):
    cmd = ["git", "--no-optional-locks", "-c", "log.showSignature=false", "-c", "core.fsmonitor=false", "-C", repo]
    try:
        done = subprocess.run(cmd + list(args), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout,
                              env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1"))
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else ""


def parse_remote(url):
    """-> (host, owner, repo) in lower case, credentials dropped."""
    url = (url or "").strip()
    m = re.match(r"(?:[a-z+]+://)?(?:[^@/]+@)?([^/:]+)(?::\d+)?[:/](.+?)(?:\.git)?/?$", url, re.I)
    if not m or url.startswith(("/", ".", "file:")):
        return "", "", ""
    parts = m.group(2).strip("/").split("/")
    return m.group(1).lower(), "/".join(parts[:-1]).lower(), parts[-1].lower()


def main_checkout(folder):
    """Main checkout of the repo that holds a folder, read from .git without starting a process."""
    home = os.path.expanduser("~").replace("\\", "/")
    while folder and folder != home and folder != os.path.dirname(folder):
        dot = os.path.join(folder, ".git")
        if os.path.isdir(dot):
            return folder
        if os.path.isfile(dot):
            try:
                with open(dot, encoding="utf-8", errors="replace") as fh:
                    gitdir = os.path.join(folder, fh.read().partition("gitdir:")[2].strip())
                with open(os.path.join(gitdir, "commondir"), encoding="utf-8", errors="replace") as fh:
                    common = os.path.normpath(os.path.join(gitdir, fh.read().strip()))
            except OSError:
                return folder   # a submodule, or a worktree whose repo is gone
            common = common.replace("\\", "/")
            return os.path.dirname(common) if common.endswith("/.git") else common
        folder = os.path.dirname(folder)
    return ""


class Project:
    def __init__(self, key, name, path, repo_dir="", remote=("", "", "")):
        self.key, self.name, self.path, self.repo_dir, self.remote = key, name, path, repo_dir, remote


def tidy(path):
    home = os.path.expanduser("~").replace("\\", "/")
    path = path.replace("\\", "/")
    return "~" + path[len(home):] if path == home or path.startswith(home + "/") else path


class Resolver:
    """Folder -> Project. Worktrees and deleted worktrees fold into the repo they belong to."""

    def __init__(self):
        self.cache, self.projects, self.pending, self.mains = {}, {}, {}, {}

    def _repo(self, folder):
        main = main_checkout(folder)
        if not main:
            return None
        if main not in self.mains:
            remote = parse_remote(git(main, "config", "--get", "remote.origin.url"))
            key = "git:" + "/".join(remote) if remote[2] else "dir:" + main
            self.projects.setdefault(key, Project(key, remote[2] or os.path.basename(main), main, main, remote))
            self.mains[main] = key
        return self.mains[main]

    def resolve(self, path):
        path = (path or "").replace("\\", "/").rstrip("/")
        if path not in self.cache:
            self.cache[path] = self._resolve(path)
        return self.cache[path]

    def _resolve(self, path):
        home = os.path.expanduser("~").replace("\\", "/")
        if not path or path == home:
            return "none"
        inner = _INNER_WORKTREE.match(path)
        if inner:
            path = inner.group("repo")
        probe = path
        while probe and probe != home and probe != os.path.dirname(probe):
            if os.path.isdir(probe):
                key = self._repo(probe)
                if key:
                    return key
                break
            probe = os.path.dirname(probe)
        for pattern in _WORKTREES:
            m = pattern.match(path)
            if m:
                key = "worktree:" + m.group("repo").lower()
                self.pending[key] = (m.group("repo"), m.group("root") + "/" + m.group("repo"))
                return key
        key = "dir:" + path
        self.projects.setdefault(key, Project(key, os.path.basename(path), path))
        return key

    def finish(self):
        """Join deleted worktrees to a known repo with the same name, when exactly one matches."""
        alias = {}
        for key, (name, path) in self.pending.items():
            wanted = name.lower()
            hits = [p.key for p in self.projects.values()
                    if wanted in (p.name.lower(), os.path.basename(p.path).lower())]
            if len(hits) == 1:
                alias[key] = hits[0]
            else:
                self.projects.setdefault(key, Project(key, name, path))
        for path, key in self.cache.items():
            self.cache[path] = alias.get(key, key)


def _domain(email):
    host = email.rsplit("@", 1)[-1].lower() if "@" in email else ""
    return "" if host in _FREE_MAIL or host.endswith("noreply.github.com") else host


def _segments(text):
    """Folder names, whole and split into words, in lower case."""
    parts = [x for x in re.split(r"[/\\]+", text.lower()) if x]
    return set(parts) | {w for x in parts for w in re.split(r"[^a-z0-9]+", x) if w}


def propose(project, email):
    """(category, reason, sure). Unclear always lands in personal."""
    path = re.sub(r"^/private(?=/)", "", tidy(project.path))   # macOS temp prefix, not a folder name
    here, owner = _segments(path), _segments("/".join(project.remote[:2]).replace(".", "/"))
    company = _domain(email).split(".")[0]
    if here & _PERSONAL_WORDS:
        return PERSONAL, "folder name says personal", True
    if company and company in here | owner:
        return WORK, "folder or git remote matches the git email domain", True
    if here & _WORK_WORDS:
        return WORK, "folder name says work", True
    return PERSONAL, "unclear, so personal", False


def group_projects(projects, default_email=""):
    """Group by parent folder and remote owner so the user confirms a handful of lines."""
    rows = []
    for p in projects:
        email = (git(p.repo_dir, "config", "user.email").strip() if p.repo_dir else "") or default_email
        rows.append((p, "/".join(x for x in p.remote[:2] if x)) + propose(p, email))
    employers = {owner for _p, owner, category, _why, sure in rows if owner and sure and category == WORK}
    groups = {}
    for p, owner, category, why, sure in rows:
        if not sure and owner in employers:
            category, why, sure = WORK, "same git remote owner as other work repos", True
        where = tidy(os.path.dirname(p.path)) if p.path else "(no folder)"
        g = groups.setdefault((where, owner, category), {
            "where": where, "remote": owner, "proposed": category, "why": why, "sure": sure, "projects": []})
        g["projects"].append(p.key)
    return [dict(groups[k], id="G%d" % n) for n, k in enumerate(sorted(groups), 1)]


def find_repos(root, depth=3):
    """Git repos below a folder, for commit counts of projects never opened in an AI tool."""
    found, base = [], os.path.abspath(os.path.expanduser(root))
    for folder, dirs, files in os.walk(base):
        if ".git" in dirs or ".git" in files:
            found.append(folder)
            dirs[:] = []
            continue
        level = folder[len(base):].count(os.sep)
        dirs[:] = [] if level >= depth else [d for d in dirs if not d.startswith(".") and
                                            d not in ("node_modules", "vendor", "venv", "Library")]
    return found


def commits(repo_dir, year, emails, until=None):
    """{identity: local date} for the user's own non-merge commits. Reads only local objects."""
    mine = {e.lower() for e in emails if e}
    own = git(repo_dir, "config", "user.email").strip().lower()
    if own:
        mine.add(own)
    if not mine:
        return {}
    text = git(repo_dir, "log", "--branches", "--remotes", "HEAD", "--no-merges", "--no-show-signature",
               "--since=%d-12-25" % (year - 1), "--format=%at%x1f%ae%x1f%s", timeout=180)
    out = {}
    for line in text.splitlines():
        parts = line.split("\x1f", 2)
        if len(parts) != 3 or parts[1].lower() not in mine or not parts[0].isdigit():
            continue
        when = dt.datetime.fromtimestamp(int(parts[0]))
        if when.year == year and (until is None or int(parts[0]) <= until.timestamp()):
            # Same author time and subject = one commit, even after a rebase, cherry-pick or second clone.
            ident = hashlib.sha1(("%s|%s|%s" % (parts[0], parts[1].lower(), parts[2])).encode()).hexdigest()
            out[ident] = when.date()
    return out


def coworkers(repo_dir, year, emails):
    mine = {e.lower() for e in emails if e} | {git(repo_dir, "config", "user.email").strip().lower()}
    names = set()
    for line in git(repo_dir, "log", "--branches", "--remotes", "--since=%d-01-01" % (year - 1),
                    "--format=%ae%x1f%an", timeout=180).splitlines():
        email, _, name = line.partition("\x1f")
        if email.lower() not in mine and "bot" not in name.lower():
            names.add(name.strip())
    return names


def folder_words(project):
    """Specific folder names above a project: often the employer or product name."""
    parts = [w for w in tidy(project.path).split("/")[1:-1] if w and not w.startswith(".")]
    return {w for w in parts if w.lower() not in _PLAIN_FOLDERS | _WORK_WORDS | _PERSONAL_WORDS and len(w) > 2}
