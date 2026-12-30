#!/usr/bin/env python3
"""decision_relay.py — routes Z2 decisions from the Intent-OS board into z1-inbox/, on a host behind its own gate.
Builder v1.7 compliant · governance_tool
HumanAIOS · S-090826-01 (v0.3 under Z2 ruling d18, S-091426-01; v0.5 under Z2's 2026-09-18 ruling: the merge is the ratification)

Zones (system_graph v0.2): the board is Z2's hand · this relay is Z3 (lands) · the /assist path is Z1 (proposes).
Rules in code, not prose:
  * SECURITY HOLD (#1004/#1006/#923): live POSTs are refused until the independently reviewed trust adapter is wired.
  * DRY_RUN is loopback-only. Separate fixture route keys sign method, path and exact body; strict frames and bounded dry replay checks apply.
  * The inner landing routines below describe the legacy workflow, not live authorization. No evidence-only receipt grants execution.
  * d18 (z1-inbox/2026-09-14/Z2_RULING_INTENTOS_LAUNCH.md): a ruling lands INSIDE the queue, not beside it.
      /decide  writes the tapped choice into the ruling's candidate block (z1-inbox/<date>/Q-BOARD-RULING-nn.md) on a
               branch z2/<id>-<date> — the candidate file and nothing else — and opens a pull request marked DECIDED
               with sha256(ruling block) and sha256(the rest of the file). A re-sent tap reuses the branch, refreshed
               from main first, and overwrites the Ruling section.
  * THE MERGE IS THE RATIFICATION (Z2, 2026-09-18, z1-inbox/2026-09-18/Z2_RULING_MERGE_IS_RATIFICATION.md): the relay
    signs nothing. Z2 reviews and merges the pull request; the person who merged it, and the merge date, are the
    signature's `by` and `at`. tools/intent_os_reconcile_v1_0.py, run on main by .github/workflows/intent-os-reconcile.yml
    after every merge, computes sha256(candidate | by=<merger> | at=<merge date> | decision=ACCEPT) over the merged bytes —
    the construction .z1-control/ratify.py verifies — appends it to z1-inbox/<date>/Z2_RULINGS_<date>.md, marks the
    candidate `ratified` in z1-inbox/INDEX.yaml and regenerates Z1_INBOX_INDEX.md in one reconcile pull request. Two
    decided branches never touch the same file, so any number of taps can land and merge in any order. With one member
    the author reviews and merges their own PR (d7's bypass, recorded as such); with more than one, the repository's
    required review makes the approver and the merger two people and the board is not a ratifier at all.
    The old /ratify path (0.3–0.4.8: a hash echoed from the board) is retired: 404 "unknown path".
  * dates and the block's `by` come from the relay's own machine (RELAY_RATIFIER, server UTC), never from the request;
    /decide refuses a candidate that is not awaiting_z2 in INDEX.yaml. Nothing on main changes until a person merges.
  * /assist returns navigator grammar only (position · destination · probability · readings), tagged by:Z1;
    an imperative in the model output is stripped and logged as DRIFT. It never writes a ruling.
  * /task (v0.4) is the agent bus: a signed request lands as a RECORD — z1-inbox/<day>/REQ-<yyyymmdd>-<nn>.md with a
    hashed request block and an empty Fulfilment section — indexed under records:, rendered, on a branch req/<id> with a
    PR. It asks Z2 for nothing and signs nothing. Any worker (a Claude Code session, a local model, a person) takes it
    by filling Fulfilment in its own PR. The tagline is recorded as sent and marked unverified: the HMAC proves the
    caller knew the secret, not who they are.
  * index helpers accept entries at any indentation — ratify.py 1.2.0 rewrites INDEX.yaml with items at column 0. The
    reconcile tool imports them from here, so the shapes it writes on main are the shapes this relay writes on a branch.
  * Dry fixtures are supported only by the synthetic test harness. Standalone dry requests remain held pending fixture provenance qualification.

Env: RELAY_SECRET (required) · GITHUB_TOKEN · GITHUB_REPO=humanaios-ui/operations · ANTHROPIC_API_KEY (optional)
     RELAY_BASIC_USER=night · RELAY_BASIC_PASS (set → basic-auth gate on every request but OPTIONS; the ngrok policy's gate, inside)
     PORT (a host's assigned port; the positional argument overrides it) · RELAY_RATIFIER=Night
     Local fixtures only: RELAY_DRY_TASK_SECRET, RELAY_DRY_DECIDE_SECRET, RELAY_DRY_HEAD (full SHA); distinct route keys required.
Qualification: run the offline --self-test and registered regression suite only.
Standalone dry listener and --input are held; this candidate is not a working live relay.
GET /healthz answers {"relay":"ok"} with no credential (the host's liveness probe); GET / behind the gate reports the configuration.
"""
import os, sys, json, hmac, hashlib, time, base64, urllib.request, re, argparse, datetime, shutil, tempfile, io, contextlib, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

# Optional Sentry error reports (added 2026-11-29). Off unless SENTRY_DSN is set; the DSN stays out of code.
# On: a 500 is sent with its stack trace only. No body, header, local variable or user data (send_default_pii off,
# include_local_variables off; this stdlib server gives the SDK no request object). Same settings as the
# Resource Miner helper (humanaios-funding-pipeline/resource-miner/resource_miner/, module sentry_watch).
_SENTRY_ON=False
def sentry_init(service):
    global _SENTRY_ON
    dsn=os.environ.get("SENTRY_DSN","").strip()
    if not dsn: return False
    try: import sentry_sdk
    except ImportError: print("SENTRY_DSN is set but sentry-sdk is not installed; error reporting stays off.",flush=True); return False
    sentry_sdk.init(dsn=dsn,environment=os.environ.get("SENTRY_ENVIRONMENT") or os.environ.get("RAILWAY_ENVIRONMENT_NAME") or "production",
                    release=os.environ.get("RAILWAY_GIT_COMMIT_SHA") or None,server_name=service,send_default_pii=False,include_local_variables=False)
    sentry_sdk.set_tag("service",service); _SENTRY_ON=True; return True
def sentry_report(exc=None):
    """Send one exception when reporting is on. A reporting fault is swallowed so the answer still goes out."""
    if not _SENTRY_ON: return
    try:
        import sentry_sdk; sentry_sdk.capture_exception(exc)
    except Exception: pass

TOOL_NAME = "decision_relay"
TOOL_VERSION = "0.5.0"  # 0.1 = 09-08 relay; 0.2 = browser CORS; 0.3 = lands in z1-inbox + INDEX.yaml (d18); 0.3.1 = body hash pinned at decide, server-side ratifier + date, idempotent ratify; 0.4.0 = /task agent bus (REQ- records), index helpers indentation-agnostic; 0.4.1 = basic-auth gate inside the relay (RELAY_BASIC_PASS), /healthz, $PORT — runs on a host; 0.4.2 = request log on stdout; 0.4.3 = the log line carries the status and the refusal reason (a gate 401 and a signature 401 read differently on the host); 0.4.4 = /assist without a model key says so instead of "dry-run"; 0.4.5 = a GitHub refusal is never swallowed: the answer carries GitHub's message and what it means for the token (the first live /decide failed as "INDEX not found" because the branch create was refused silently); the self-test drives the GitHub path through a stub; 0.4.6 = /ratify resumes a ratification GitHub refused mid-way (Z2's falsifier, #388): a RATIFIED candidate behind an awaiting_z2 index entry is completed by the identical echo, nothing rewritten; 0.4.7 = /ratify refreshes the branch from main before it writes (14 taps landed in one minute on 2026-09-18; two ratifications from one base cannot both merge — ratify, merge, then the next); 0.4.8 = a ratification whose PENDING PR was merged or closed before the echo lands in a new PR (#391 and #393 were merged as PENDING); 0.5.0 = the merge is the ratification (Z2, 2026-09-18): /decide lands DECIDED, the relay signs nothing, /ratify is retired, tools/intent_os_reconcile_v1_0.py signs on main after each merge with the merger and the merge date
TOOL_CATEGORY = "governance_tool"
TOOL_SESSION = "S-091426-01"
TOOL_ZONE = 1  # matches tools-manifest.yaml (HAIOS-TOOL-051). The docstring names this relay as Z3 (it lands with a token); raising the declared zone is a Z2 ratification act, not a marker edit

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET=os.environ.get("RELAY_SECRET",""); TOKEN=os.environ.get("GITHUB_TOKEN","")
REPO=os.environ.get("GITHUB_REPO","humanaios-ui/operations"); DRY=os.environ.get("DRY_RUN")=="1"
SEEN={}; IMPERATIVE=re.compile(r"\b(you must|you should|you need to|revoke|delete|do not|don't|immediately|stop)\b",re.I)
INDEX="z1-inbox/INDEX.yaml"; RENDERED="Z1_INBOX_INDEX.md"; RATIFIERS=("Night",)
# The ratifier is configured on the machine that holds the token, at intake — never taken from the request. A caller who
# knows the HMAC secret can send any tagline; it cannot make this relay sign as someone else.
RATIFIER=os.environ.get("RELAY_RATIFIER","Night")
def now_utc(): return datetime.datetime.now(datetime.timezone.utc)
def server_ts(): return now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")

def sha(b): return hashlib.sha256(b).hexdigest()
def content_ref(content, user_key=None):
    """fingerprint of user content that leaves the relay INSTEAD of the content.
    HMAC keyed with a user-held key (USER_KEY env, set at intake, never transmitted); bare sha would be guessable.
    canonical = whitespace-collapsed UTF-8. Verify a later voluntary disclosure by recomputing and comparing."""
    key=(user_key or os.environ.get("USER_KEY","")).encode()
    if not key: raise ValueError("REFUSED: USER_KEY not set; a keyless fingerprint is dictionary-guessable")
    canon=" ".join(str(content).split()).encode()
    return hmac.new(key,canon,hashlib.sha256).hexdigest()
class GitHubError(Exception):
    """a GitHub refusal, carrying the status and GitHub's own message (never the token) so the board can show what was refused"""
    def __init__(self,method,path,code,message):
        super().__init__(f"GitHub {method} {path.split('?')[0]}: HTTP {code} — {message}"); self.code=code; self.message=message or ""
def gh(method,path,data=None):
    req=urllib.request.Request(f"https://api.github.com{path}",method=method,data=json.dumps(data).encode() if data else None,
        headers={"Authorization":f"token {TOKEN}","Accept":"application/vnd.github+json","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            raw=r.read()
            return json.loads(raw) if raw.strip() else None  # 204 (the merge API when a branch already carries main) has no body
    except urllib.error.HTTPError as e:
        try: msg=json.loads(e.read().decode()).get("message","")
        except Exception: msg=""
        raise GitHubError(method,path,e.code,msg or str(e.reason)) from None
def token_hint(e):
    """what a GitHub refusal means for GITHUB_TOKEN, the token Z2 set at intake (runbook §4c). The board shows this line."""
    m=e.message.lower()
    if e.code==401: why="GITHUB_TOKEN is invalid or expired"
    elif e.code in (403,404) and "access token" in m: why=("GITHUB_TOKEN cannot do this: a fine-grained token needs Contents, Pull requests and Issues read & write on this "
                                                          "repository, and an organisation-owned repository must have approved the token")
    elif e.code==403: why="GitHub refused — a ruleset or branch protection may block the relay's branch, or the token lacks a permission"
    elif e.code==404: why="GITHUB_TOKEN cannot see this repository (a fine-grained token answers 404 where access is missing)"
    else: why="GitHub refused"
    return f"{why} ({e})"
def make_branch(br):
    """refs/heads/<br> from main. True = created; False = it already existed (a re-sent tap, or a reserved id); anything else
    raises with GitHub's message and the token hint — the live relay once swallowed this and reported 'INDEX not found' (2026-09-17)."""
    try: base=gh("GET",f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
    except GitHubError as e: raise ValueError(f"could not read main: {token_hint(e)}") from e
    try: gh("POST",f"/repos/{REPO}/git/refs",{"ref":f"refs/heads/{br}","sha":base}); return True
    except GitHubError as e:
        if e.code==422 and "already exists" in e.message.lower(): return False
        raise ValueError(f"could not create branch {br}: {token_hint(e)}") from e
def refresh_branch(br):
    """Merge main into refs/heads/<br> before a re-sent tap writes, so the branch carries the current candidate and
    its pull request shows only the Ruling section as its diff. True = main merged in; False = nothing to merge;
    a conflict (the candidate itself changed on main since the earlier tap) or a refusal raises."""
    try: r=gh("POST",f"/repos/{REPO}/merges",{"base":br,"head":"main","commit_message":f"refresh {br} from main"})
    except GitHubError as e:
        if e.code==409: raise ValueError(f"{br} conflicts with main — the candidate changed on main since the earlier tap; close that pull request and delete the branch on GitHub, then tap again") from e
        raise ValueError(f"could not refresh {br} from main: {token_hint(e)}") from e
    return r is not None  # 201 with the merge commit → True; 204 with no body (the branch already carries main) → False
def open_pr(br,title,body):
    """The pull request for a branch: opened, or — only when GitHub answers 422 "already exists" for this head (a re-sent
    tap) — the open one, retitled. Any other refusal raises with GitHub's message and the token hint (a 403 here is
    Pull requests: write missing); an "exists" answer with no open PR to reuse raises too, never an IndexError."""
    try: return gh("POST",f"/repos/{REPO}/pulls",{"title":title,"head":br,"base":"main","body":body}),True
    except GitHubError as e:
        if not (e.code==422 and "already exist" in e.message.lower()): raise ValueError(f"could not open the pull request for {br}: {token_hint(e)}") from e
        try: prs=gh("GET",f"/repos/{REPO}/pulls?state=open&head={REPO.split('/')[0]}:{br}")
        except GitHubError as e2: raise ValueError(f"could not list pull requests for {br}: {token_hint(e2)}") from e2
        if not prs: raise ValueError(f"GitHub says a pull request already exists for {br} but none is open — reopen or close it on GitHub, then re-send ({e})")
        pr=prs[0]
        try: gh("PATCH",f"/repos/{REPO}/pulls/{pr['number']}",{"title":title,"body":body})
        except GitHubError as e3: raise ValueError(f"could not update pull request #{pr['number']} for {br}: {token_hint(e3)}") from e3
        return pr,False
def short_q(q,n=110):
    """the question on one line, cut at a word if longer than n — for a PR title or a comment's first line"""
    q=" ".join(str(q or "").split())
    return q if len(q)<=n else q[:n].rsplit(" ",1)[0]+"…"
def pr_title(rid,q,choice,qid):
    """'Z2 ruling d14: LPCS — independent check (a), … or none? → later (Q-BOARD-RULING-14)': the PR list reads as decisions"""
    return f"Z2 ruling {rid}: {short_q(q)} → {choice} ({qid})"
def written_so_far(written):
    return f"written before the refusal: {', '.join(written) if written else 'nothing'}; the branch is {'partially changed — Z2 completes or reverts it by hand' if written else 'unchanged'}"

# ---------- the two stores: GitHub (a branch) or a local copy (DRY_RUN / self-test) ----------
class GitHubStore:
    def __init__(self,branch): self.branch=branch; self._seen=False  # True once the branch is known to exist and be visible
    def _probe(self):
        """A contents 404 means one of three things: the file is absent, the branch is absent, or the token cannot see the
        repository (a fine-grained token answers 404 where access is missing). One ref probe per store settles which."""
        if self._seen: return
        try: gh("GET",f"/repos/{REPO}/git/ref/heads/{self.branch}"); self._seen=True; return
        except GitHubError as e:
            if e.code!=404: raise ValueError(f"could not read branch {self.branch}: {token_hint(e)}") from e
        try: gh("GET",f"/repos/{REPO}")
        except GitHubError as e2: raise ValueError(f"{REPO} is not visible to GITHUB_TOKEN: {token_hint(e2)}") from e2
        raise ValueError(f"branch {self.branch} does not exist on GitHub — nothing landed there; re-send from /decide")
    def get(self,path):
        try: r=gh("GET",f"/repos/{REPO}/contents/{path}?ref={self.branch}")
        except GitHubError as e:
            if e.code==404: self._probe(); return None,None  # the branch is there and visible: the file is absent
            raise ValueError(f"could not read {path} on {self.branch}: {token_hint(e)}") from e
        self._seen=True
        return base64.b64decode(r["content"]).decode(), r["sha"]
    def put(self,path,text,msg):
        _,cur=self.get(path); body={"message":msg,"content":base64.b64encode(text.encode()).decode(),"branch":self.branch}
        if cur: body["sha"]=cur
        try: gh("PUT",f"/repos/{REPO}/contents/{path}",body)
        except GitHubError as e: raise ValueError(f"could not write {path} on {self.branch}: {token_hint(e)}") from e
class LocalStore:
    """Synthetic fixture overlay. Reads do not create files; source bytes stay untouched."""
    def __init__(self,out,src=None):
        self.out=os.path.abspath(out)
        self.src=os.path.abspath(src or ROOT)
        if os.path.realpath(self.out)==os.path.realpath(self.src):
            raise ValueError("fixture source and output must differ")
    def _p(self,root,path):
        if not isinstance(path,str) or not path or os.path.isabs(path):
            raise ValueError("invalid fixture path")
        parts=path.split("/")
        if any(part in ("",".","..") for part in parts):
            raise ValueError("invalid fixture path")
        if not (path==RENDERED or path.startswith("z1-inbox/")):
            raise ValueError("file is outside fixture scope")
        if os.path.islink(root):
            raise ValueError("fixture root must not be a link")
        root=os.path.realpath(root)
        p=root
        for part in parts:
            p=os.path.join(p,part)
            if os.path.islink(p):
                raise ValueError("fixture links are not supported")
        if os.path.commonpath((root,os.path.realpath(p)))!=root:
            raise ValueError("file is outside fixture scope")
        return p
    def get(self,path):
        p=self._p(self.out,path)
        if not os.path.exists(p):
            p=self._p(self.src,path)
            if not os.path.exists(p): return None,None
        if not os.path.isfile(p):
            raise ValueError("fixture must be a regular file")
        with open(p,encoding="utf-8",newline="") as f:
            text=f.read()
        if "\r" in text:
            raise ValueError("fixture must use LF line endings")
        return text,"local"
    def put(self,path,text,msg):
        p=self._p(self.out,path)
        if "\r" in text:
            raise ValueError("fixture must use LF line endings")
        os.makedirs(os.path.dirname(p),exist_ok=True)
        with open(p,"w",encoding="utf-8",newline="") as f:
            f.write(text)

def store(branch):
    return LocalStore(os.path.join(ROOT,"relay_out")) if DRY else GitHubStore(branch)

# ---------- pure text operations over the inbox (the same shapes .z1-control/ratify.py writes) ----------
def qid_for(d):
    q=d.get("qid")
    if q and re.fullmatch(r"Q-[A-Z0-9\-]+",q): return q
    m=re.fullmatch(r"d(\d+)",str(d.get("id","")))
    if not m: raise ValueError("ruling id is not d<n> and no qid given")
    return f"Q-BOARD-RULING-{int(m.group(1)):02d}"
def item_indent(index_text,section="candidates"):
    """Indentation of the list items under `candidates:` / `records:` — 2 spaces in the hand-written index, 0 after
    ratify.py 1.2.0's yaml dump. Both are valid YAML; mixing them inside one list is not, so writes must match."""
    m=re.search(rf"(?m)^{section}:\n( *)- ",index_text)
    if m: return m.group(1)
    m=re.search(r"(?m)^candidates:\n( *)- ",index_text)
    return m.group(1) if m else ""  # no items anywhere: column 0, the shape ratify.py 1.2.0 writes today
def cand_path(index_text,qid):
    m=re.search(rf"(?m)^( *)- q_id: {re.escape(qid)}\n(?:\1  .*\n)*?\1  path: \"?([^\"\n]+?)\"?$",index_text)
    if not m: raise ValueError(f"{qid} is not a candidate in {INDEX}")
    return m.group(2)
def ruling_block(d):
    return ("RULING %s\n  by: %s (tagline)\n  project: %s\n  question: %s\n  choice: %s\n  note: %s\n  at: %s\n  status: DECIDED\n"
            % (d["id"],d["tagline"],d["project"],d["q"],d["choice"],d.get("note",""),d["ts"]))
RULING_SEC=re.compile(r"(?ms)^## Ruling\n.*?(?=^## |\Z)")
def strip_ruling(cand_text):
    """The candidate with its `## Ruling` section removed — the bytes /decide pins and the reconcile tool re-checks."""
    return RULING_SEC.sub("## Ruling\n\n",cand_text,count=1) if RULING_SEC.search(cand_text) else cand_text
def body_hash(cand_text): return sha(strip_ruling(cand_text).encode())
def write_choice(cand_text,choice,by,ts,status,block,block_hash,bhash):
    """Fill the candidate's `## Ruling` section with the choice, the full ruling block, its hash, and the hash of the rest
    of the file. Idempotent: a second /decide overwrites the same section."""
    sec=(f"## Ruling\n\nchoice: {choice}\nby: {by}\nat: {ts}\nstatus: {status}\nblock_hash: {block_hash}\nbody_hash: {bhash}\n\n"
         f"```\n{block}```\n")
    if RULING_SEC.search(cand_text): return RULING_SEC.sub(lambda m: sec+"\n",cand_text,count=1)
    return cand_text.rstrip("\n")+"\n\n"+sec
def ruling_fields(cand_text):
    """choice / by / at / status / block_hash / body_hash / block as written by /decide (DECIDED; PENDING before 0.5.0), or None."""
    m=RULING_SEC.search(cand_text)
    if not m: return None
    sec=m.group(0); f={k:(re.search(rf"^{k}: (.*)$",sec,re.M) or [None,None])[1] for k in ("choice","by","at","status","block_hash","body_hash")}
    b=re.search(r"```\n(.*?)```",sec,re.S); f["block"]=b.group(1) if b else None
    return f
def cand_status(index_text,qid):
    m=re.search(rf"(?m)^( *)- q_id: {re.escape(qid)}\n(?:\1  .*\n)*?\1  status: (\S+)",index_text)
    return m.group(2) if m else None
def signature(candidate_bytes,by,at,decision="ACCEPT"):
    """sha256(candidate | by=… | at=… | decision=…), per CLAUDE.md — byte-identical to .z1-control/ratify.py."""
    return hashlib.sha256(candidate_bytes+f"|by={by}|at={at}|decision={decision}".encode()).hexdigest()
def index_mark_ratified(index_text,qid,by,at,ruling_rel,digest):
    ind=item_indent(index_text); f=ind+"  "
    block=re.search(rf"(^{ind}- q_id: {re.escape(qid)}\n)(.*?)(?=^{ind}- q_id: |^records:|\Z)",index_text,re.M|re.S)
    if not block: raise ValueError(f"could not locate {qid} in {INDEX}")
    head,body=block.group(1),block.group(2)
    if not re.search(rf"^{f}status: awaiting_z2\n",body,re.M): raise ValueError(f"{qid} is not awaiting_z2; a decision is not re-taken by overwriting it")
    body=re.sub(rf"^{f}status: .*\n",f"{f}status: ratified\n",body,count=1,flags=re.M)
    add=f'{f}ratified_by: {by}\n{f}ratified_at: "{at}"\n{f}z2_ruling: "{ruling_rel}"\n{f}z2_hash: "{digest}"\n'
    trailing=""
    while body.endswith("\n\n"): body,trailing=body[:-1],"\n"
    return index_text[:block.start()]+head+body+add+trailing+index_text[block.end():]
def recount(index_text):
    """Recompute counts: from the entries actually present — never from a branch's starting snapshot, which two
    concurrent request PRs would both increment from N to N+1 (the failure mode .z1-control/ratify.py documents).
    Written back in whichever shape the file uses: inline `{candidates: n, records: m}` or a block."""
    ind=item_indent(index_text)
    cands=len(re.findall(rf"(?m)^{ind}- q_id: ",index_text))
    rs=re.search(r"(?ms)^records:.*?(?=^excluded:|\Z)",index_text); rsec=rs.group(0) if rs else ""
    rind=item_indent(index_text,"records")
    recs=len(re.findall(rf"(?m)^{rind}- path: ",rsec))
    m=re.search(r"counts: \{candidates: (\d+), records: (\d+)\}",index_text)
    if m: return index_text[:m.start()]+f"counts: {{candidates: {cands}, records: {recs}}}"+index_text[m.end():]
    m=re.search(r"(?m)^counts:\n( *)candidates: (\d+)\n\1records: (\d+)\n",index_text)
    if not m: raise ValueError("counts: line not found")
    return index_text[:m.start()]+f"counts:\n{m.group(1)}candidates: {cands}\n{m.group(1)}records: {recs}\n"+index_text[m.end():]
def yq(s):
    """A YAML double-quoted scalar: JSON string syntax is a subset of it, so user text with quotes, colons or
    backslashes cannot break the index."""
    return json.dumps(str(s),ensure_ascii=False)
def index_add_record(index_text,path,title,note):
    if f'path: "{path}"' in index_text or f"path: {path}\n" in index_text: return index_text
    # `records: []` is a valid empty list (ratify.py writes it); it must become a block before an item can go under it
    index_text=re.sub(r"(?m)^records: \[\]\s*$","records:",index_text,count=1)
    if "records:\n" not in index_text: raise ValueError("records: section not found")
    ind=item_indent(index_text,"records"); f=ind+"  "
    rec=f'records:\n{ind}- path: {yq(path)}\n{f}title: {yq(title)}\n{f}note: {yq(note)}\n'
    return recount(index_text.replace("records:\n",rec,1))
def rendered_index(index_text,read):
    """Z1_INBOX_INDEX.md exactly as .z1-control/render.py would write it for this INDEX text."""
    sys.path.insert(0,os.path.join(ROOT,".z1-control"))
    import yaml, validate as v, render as r  # noqa: E402
    return r.render(yaml.load(index_text,Loader=v.StrictLoader),read=read)

# ---------- the three paths ----------
def land(d, *, expected_candidate_sha256=None):
    """/decide — choice → the candidate's Ruling section on a branch → pull request (DECIDED).
    returns {pr, number, hash, body_hash, path, branch, qid, choice, ts}. Dates and the block's `by` come from this
    machine, not from the request. The branch carries one file — the candidate — so any number of decided branches
    merge in any order; the merge is the ratification and the reconcile job on main does the signing."""
    ts=server_ts(); day=ts[:10]; qid=qid_for(d); br=f"z2/{d['id']}-{day}"
    dd={**d,"tagline":RATIFIER,"ts":ts}; block=ruling_block(dd); h=sha(block.encode())
    if not DRY and not make_branch(br): refresh_branch(br)  # a re-sent tap: the branch is reused, brought up to main first; a refusal raises with GitHub's message
    st=store(br)
    idx,_=st.get(INDEX)
    if idx is None: raise ValueError(f"{INDEX} not found on {br}")
    if cand_status(idx,qid)!="awaiting_z2": raise ValueError(f"{qid} is not awaiting_z2; nothing to decide")
    path=cand_path(idx,qid); cand,_=st.get(path)
    if cand is None: raise ValueError(f"{path} not found")
    require_candidate_pin(cand, expected_candidate_sha256)
    bh=body_hash(cand)
    try: st.put(path,write_choice(cand,d["choice"],RATIFIER,ts,"DECIDED",block,h,bh),f"z2 {d['id']} ({qid}): {d['choice']} — DECIDED, hash {h[:16]}")
    except ValueError as e: raise ValueError(f"{e} — {written_so_far([])}") from e
    body=(f"# {qid} — {d['q']}\n\n```\n{block}```\n\nhash: `{h}`\nbody_hash: `{bh}`\n\n**The merge is the ratification.** This pull request changes one file, `{path}`, Ruling section only. "
          f"Review it; merging it is the Z2 act: whoever merges, and the merge date, become the signature's `by` and `at`. "
          f"`.github/workflows/intent-os-reconcile.yml` then signs the merged bytes as `.z1-control/ratify.py` would, records the signature in `z1-inbox/<date>/Z2_RULINGS_<date>.md`, "
          f"marks the candidate `ratified` in `{INDEX}` and regenerates `{RENDERED}` in a reconcile pull request. Nothing here is signed until it is merged.\n")
    out={"hash":h,"body_hash":bh,"path":path,"branch":br,"qid":qid,"choice":d["choice"],"ts":ts}
    if DRY: return {"pr":"DRY","number":0,**out}
    # the DECIDED block is on the branch now — durable state. If the PR cannot be opened the answer is still DECIDED, with
    # the refusal as a warning, never an ERROR that says nothing happened.
    try: pr,_=open_pr(br,pr_title(d['id'],d['q'],d['choice'],qid),body)
    except ValueError as e: return {"pr":None,"number":0,"warning":f"landed on {br} (hash {h[:16]}…) but no pull request: {e}. Re-send to try again — the branch is reused",**out}
    return {"pr":pr["html_url"],"number":pr["number"],**out}

REQ_KINDS=("pr","answer","ruling")
def canon_ask(ask): return "\n".join(l.rstrip() for l in str(ask).strip().splitlines())
def req_block(d):
    """The hashed block pins every request field: the ask enters as its own sha256 (it is multi-line and lives in
    the record's `## Ask` section verbatim, so a reader recomputes it from there)."""
    return ("REQUEST %s\n  title: %s\n  lane: %s\n  wants: %s\n  tagline: %s (as sent; unverified)\n  ask_sha256: %s\n  at: %s\n"
            % (d["id"],d["title"],d.get("lane") or "—",d["wants"],d.get("tagline") or "—",sha(canon_ask(d["ask"]).encode()),d["ts"]))
def next_req_id(index_text,day,taken=()):
    """Next id: the day is a NAMESPACE (the folder the record lives in), not a window or a quota — resource-based
    operations put no calendar cap on requests, so the counter simply grows (-01 … -99, -100, …). Counted from the
    index (merged) plus `taken` (ids reserved by existing req/ branches: landed, not yet merged)."""
    compact=day.replace("-",""); n=max([0,*taken])
    for m in re.finditer(rf"z1-inbox/{re.escape(day)}/REQ-{compact}-(\d+)\.md",index_text): n=max(n,int(m.group(1)))
    return f"REQ-{compact}-{n+1:02d}"
def reserved_req_ids(day):
    """Ids already reserved by req/ branches on GitHub for this day (a request is reserved the moment its branch
    exists, before its PR merges into the index)."""
    compact=day.replace("-",""); out=set()
    for ref in gh("GET",f"/repos/{REPO}/git/matching-refs/heads/req/req-{compact}-"):
        m=re.search(rf"heads/req/req-{compact}-(\d+)$",ref.get("ref",""))
        if m: out.add(int(m.group(1)))
    return out
def req_record(d,block,h):
    return (f"# Agent request {d['id']} — {d['title']}\n\n"
            f"**Requested via:** tools/decision_relay.py v{TOOL_VERSION} (`/task`) · tagline as sent: `{d.get('tagline') or '—'}` (unverified — the HMAC proves the caller knew the secret, not who they are)\n"
            f"**At:** {d['ts']}\n**Lane:** {d.get('lane') or '—'}\n**Wants:** {d['wants']}\n**Status:** OPEN\n\n"
            f"This is a RECORD, not a candidate: it asks Z2 for nothing and carries no falsifier. A worker — a Claude Code session, a local model behind the relay, or a person — takes it by filling the Fulfilment section in its own PR and citing `{d['id']}` in that PR's body. Governance is unchanged: anything the work needs ratified goes through a candidate block as always.\n\n"
            f"## Ask\n\n{canon_ask(d['ask'])}\n\n"
            f"## Request block\n\n```\n{block}```\n\nhash: `{h}` — sha256 of the block above; `ask_sha256` inside it is sha256 of the `## Ask` section (lines right-stripped, outer whitespace stripped), so an edited ask breaks the hash.\n\n"
            f"## Fulfilment\n\ntaken_by:\npr:\nmerged:\nat:\n")
def one_line(d,name,maxlen,required=False):
    """A one-line metadata field as it will be written into the fenced, hashed request block: a string (never a coerced
    None/number), no newlines or control characters, and no backtick — a backtick could close the block's fence, and the
    record would no longer parse back to the bytes that were hashed."""
    v=d.get(name)
    if v is None or v=="":
        if required: raise ValueError(f"a request needs a {name}")
        return ""
    if not isinstance(v,str): raise ValueError(f"{name} must be a string")
    v=v.strip()
    if not v and required: raise ValueError(f"a request needs a {name}")
    if any(ord(c)<32 for c in v) or "`" in v: raise ValueError(f"{name} is one line: no newlines, control characters or backticks")
    if len(v)>maxlen: raise ValueError(f"{name} is at most {maxlen} characters")
    return v
def task(d):
    """/task — a signed request → REQ record in z1-inbox (records:, rendered) on a branch → PR. Nothing is decided, nothing
    is signed. Fields: title, ask, wants (pr|answer|ruling), lane (optional), tagline (recorded as sent)."""
    title=one_line(d,"title",140,required=True); lane=one_line(d,"lane",80); tagline=one_line(d,"tagline",80)
    ask=d.get("ask")
    if not isinstance(ask,str) or not ask.strip(): raise ValueError("a request needs an ask (a string)")
    ask=canon_ask(ask)
    if re.search(r"(?m)^## ",ask): raise ValueError("the ask may not contain a level-2 heading line (## …): the record's own sections are delimited by them")
    wants=d.get("wants","pr")
    if not isinstance(wants,str) or wants.strip().lower() not in REQ_KINDS: raise ValueError(f"wants must be one of {REQ_KINDS}")
    wants=wants.strip().lower()
    ts=server_ts(); day=ts[:10]
    # the id is numbered from main's index (merged requests) plus the req/ branches already on GitHub (landed, unmerged);
    # creating the branch ref is the atomic step — GitHub refuses a ref that exists — so a collision refuses, never reuses
    st=store("main"); idx,_=st.get(INDEX)
    if idx is None: raise ValueError(f"{INDEX} not found")
    rid=next_req_id(idx,day,reserved_req_ids(day) if not DRY else ()); br=f"req/{rid.lower()}"
    if not DRY:
        if not make_branch(br): raise ValueError(f"{rid} was reserved by another request between read and write ({br} exists); resend to take the next id")
        st=store(br); idx,_=st.get(INDEX)
        if idx is None: raise ValueError(f"{INDEX} not found on {br}")
    path=f"z1-inbox/{day}/{rid}.md"
    # a request that merged (and had its req/ branch deleted) between the index read and the ref create is on main now
    # but was in neither the index we read nor the reservations: re-read at the branch and refuse rather than overwrite
    if st.get(path)[0] is not None or f"/{rid}.md" in idx: raise ValueError(f"{path} already exists on the base; resend to take the next id")
    dd={**d,"id":rid,"title":title,"ask":ask,"wants":wants,"ts":ts,"tagline":tagline,"lane":lane}
    block=req_block(dd); h=sha(block.encode())
    written=[]
    try:
        st.put(path,req_record(dd,block,h),f"{rid}: {title} — OPEN, hash {h[:16]}"); written.append(path)
        idx=index_add_record(idx,path,f"Agent request {rid} — {title}",f"OPEN · wants {wants} · lane {dd['lane'] or '—'} · landed by decision_relay.py /task; fulfilled by a worker's PR citing {rid}")
        st.put(INDEX,idx,f"INDEX: {rid} recorded"); written.append(INDEX)
        st.put(RENDERED,rendered_index(idx,lambda rel: st.get(rel)[0] or ""),f"render Z1_INBOX_INDEX.md: {rid}"); written.append(RENDERED)
    except ValueError as e: raise ValueError(f"{e} — {written_so_far(written)}") from e
    out={"id":rid,"hash":h,"path":path,"branch":br,"wants":wants,"ts":ts}
    if DRY: return {"status":"OPEN","pr":"DRY","number":0,**out}
    body=(f"# {rid} — {title}\n\n```\n{block}```\n\nhash: `{h}`\n\nAn agent request landed by tools/decision_relay.py `/task`. Merging this records the request; the work itself "
          f"is a separate PR that fills `{path}` § Fulfilment and cites `{rid}`. No decision is asked of Z2 here.\n\n## Prediction (SMAG calibration)\n\nsmag_p: 0.95\n\nmolt_tier_claimed: 0\n")
    # the record is on the branch — durable. A refused PR is a warning on an OPEN answer, not an ERROR that says nothing landed.
    try: pr,_=open_pr(br,f"{rid}: {title}",body)
    except ValueError as e: return {"status":"OPEN","pr":None,"number":0,"label":None,"label_error":None,"warning":f"landed on {br} but no pull request: {e}",**out}
    # the label is how workers find requests; if it cannot be applied the request still landed, and the response says so
    try: gh("POST",f"/repos/{REPO}/issues/{pr['number']}/labels",{"labels":["agent-request"]}); label,label_error="agent-request",None
    except GitHubError as e: label,label_error=None,f"label not applied: {token_hint(e)}"
    return {"status":"OPEN","pr":pr["html_url"],"number":pr["number"],"label":label,"label_error":label_error,**out}

def assist(d):
    """Z1: reframe the decision in plain terms tied to the north star. Navigator grammar only."""
    key=os.environ.get("ANTHROPIC_API_KEY")
    prompt=("You are Z1 in HumanAIOS. Z2 is deciding: %s\nOptions: %s\nContext: %s\nNorth star: fund and operate a recovery center; GRBS profits go there.\n"
            "Answer in navigator grammar only — no imperatives to Z2, no calendar horizons (this project is resource-based: name resources, never deadlines). "
            "Give: position (one line), each option's reading (one line each, plain words), probability each option advances the north star for the resources it "
            "consumes, and what would prove the favoured reading wrong. Under 120 words.") % (d["q"],d.get("opts"),d.get("s",""))
    if DRY:
        text="position: relay dry-run · no model call · readings not generated"
    elif not key:  # live relay, no model endpoint yet: say so plainly — "dry-run" on a live host misreads (Z2 saw it 2026-09-17 22:37Z)
        text="position: no model key on this relay (ANTHROPIC_API_KEY unset; Q-INTENTOS-BUS-01 d27 decides the endpoint) · readings not generated · the tap itself was signed, gated and answered"
    else:
        req=urllib.request.Request("https://api.anthropic.com/v1/messages",data=json.dumps({"model":"claude-sonnet-4-6","max_tokens":400,"messages":[{"role":"user","content":prompt}]}).encode(),
            headers={"x-api-key":key,"anthropic-version":"2023-06-01","content-type":"application/json"})
        with urllib.request.urlopen(req) as r: text="".join(b.get("text","") for b in json.load(r)["content"])
    drift=[m.group(0) for m in IMPERATIVE.finditer(text)]
    if drift: text=IMPERATIVE.sub("[…]",text)
    return {"by":"Z1","text":text,"drift":drift,"note":"advice, not a ruling; nothing is written"}

BASIC_USER=os.environ.get("RELAY_BASIC_USER","night"); BASIC_PASS=os.environ.get("RELAY_BASIC_PASS","")
# Relay ingress containment, #923 / #1004 / #1562. No second grant issuer.
# The #1006 evidence-only adapter must not be promoted to execution authority.
# Live POSTs stay closed until a reviewed, rollback-resistant grant consumer is wired.
DRY_TASK_SECRET = os.environ.get("RELAY_DRY_TASK_SECRET", "")
DRY_DECIDE_SECRET = os.environ.get("RELAY_DRY_DECIDE_SECRET", "")
DRY_HEAD = os.environ.get("RELAY_DRY_HEAD", "")
DRY_ROUTES = ("/assist", "/task", "/decide")
MAX_BODY = 16384
BODY_TIMEOUT = 5.0
NONCE_LIMIT = 4096
NONCE_LOCK = threading.Lock()



def basic_ok(header):
    """Basic auth is transport filtering only; it grants no action authority."""
    if not BASIC_PASS:
        return True
    if type(header) is not str or len(header) > 2048 or not header.startswith("Basic "):
        return False
    try:
        raw = base64.b64decode(header[6:], validate=True)
        user, sep, password = raw.partition(b":")
        return bool(sep) and hmac.compare_digest(user, BASIC_USER.encode("utf-8")) and hmac.compare_digest(password, BASIC_PASS.encode("utf-8"))
    except (ValueError, UnicodeError):
        return False


class IngressRefusal(ValueError):
    def __init__(self, code, reason):
        super().__init__(reason)
        self.code = code
        self.reason = reason


def refuse(code, reason):
    raise IngressRefusal(code, reason)


def bounded_body(handler):
    """One explicit, bounded frame; no chunked or conflicting framing."""
    headers = handler.headers
    if headers.get_all("Transfer-Encoding") or headers.get_all("Expect"):
        refuse(400, "unsupported framing")
    lengths = headers.get_all("Content-Length", [])
    if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,8}", lengths[0]):
        refuse(400, "invalid content length")
    length = int(lengths[0])
    if not 0 < length <= MAX_BODY:
        refuse(413, "body size")
    types = headers.get_all("Content-Type", [])
    if len(types) != 1 or types[0].strip().lower() not in (
        "application/json", "application/json; charset=utf-8"
    ):
        refuse(415, "content type")
    # temporal_class: TECHNICAL_SAFETY
    deadline = time.monotonic() + BODY_TIMEOUT
    chunks = bytearray()
    while len(chunks) < length:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            refuse(408, "body timeout")
        handler.connection.settimeout(remaining)
        try:
            part = handler.rfile.read1(min(4096, length - len(chunks)))
        except (TimeoutError, OSError):
            refuse(408, "body timeout")
        if not part:
            refuse(400, "truncated body")
        chunks.extend(part)
    handler.connection.settimeout(BODY_TIMEOUT)
    return bytes(chunks)


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def reject_constant(_value):
    raise ValueError("nonfinite constant")


def dry_signature(key, path, body):
    message = b"humanaios.relay.dry.v1\x00POST\x00" + path.encode("ascii") + b"\x00" + body
    return hmac.new(key.encode("utf-8"), message, hashlib.sha256).hexdigest()


def dry_request(path, body, signatures, now=None):
    """Local fixture auth only. No identity, grant, or live authority is inferred."""
    keys = {"/assist": SECRET, "/task": DRY_TASK_SECRET, "/decide": DRY_DECIDE_SECRET}
    if path not in keys:
        refuse(404, "unknown path")
    key = keys[path]
    if not key or sum(value == key for value in keys.values()) != 1:
        refuse(503, "dry route key unavailable")
    if len(signatures) != 1 or not re.fullmatch(r"[0-9a-f]{64}", signatures[0]):
        refuse(401, "bad signature")
    if not hmac.compare_digest(signatures[0], dry_signature(key, path, body)):
        refuse(401, "bad signature")
    try:
        d = json.loads(body.decode("utf-8"), object_pairs_hook=strict_object,
                       parse_constant=reject_constant)
    except (ValueError, UnicodeError, RecursionError):
        refuse(400, "not json")
    if type(d) is not dict:
        refuse(400, "not json object")
    now = time.time() if now is None else now
    epoch, nonce = d.get("epoch"), d.get("nonce")
    if type(epoch) not in (int, float) or not now - 300 <= epoch <= now + 300:
        refuse(401, "stale timestamp")
    if type(nonce) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{8,128}", nonce):
        refuse(400, "invalid nonce")
    if path in ("/task", "/decide"):
        if not re.fullmatch(r"[0-9a-f]{40}", DRY_HEAD):
            refuse(503, "dry scope unavailable")
        if d.get("repo") != REPO or d.get("head") != DRY_HEAD:
            refuse(403, "scope mismatch")
    if path == "/decide":
        pin = d.get("candidate_sha256")
        if type(pin) is not str or not re.fullmatch(r"[0-9a-f]{64}", pin):
            refuse(400, "candidate pin required")
        rid = d.get("id")
        qid = d.get("qid")
        if type(rid) is not str or not re.fullmatch(r"d[0-9]{1,8}", rid):
            refuse(400, "invalid decision id")
        if qid is not None and (type(qid) is not str or not re.fullmatch(r"Q-[A-Z0-9-]{1,100}", qid)):
            refuse(400, "invalid decision id")
    # This cache is strictly for dry fixtures. Live replay protection belongs to
    # the one authoritative grant consumer in #1006; no process-local fallback.
    with NONCE_LOCK:
        for old in tuple(SEEN):
            if SEEN[old] < now:
                del SEEN[old]
        token = (path, nonce)
        if token in SEEN:
            refuse(409, "replay")
        if len(SEEN) >= NONCE_LIMIT:
            refuse(503, "dry replay capacity")
        SEEN[token] = epoch + 300
    return d


def require_candidate_pin(candidate, expected):
    """The decision must match the full bytes the caller pinned, not a new hash."""
    if expected is not None and not hmac.compare_digest(sha(candidate.encode("utf-8")), expected):
        refuse(409, "candidate changed")


def relay_post(handler):
    handler.close_connection = True
    try:
        if len(handler.headers.get_all("Authorization", [])) > 1:
            refuse(400, "duplicate authorization")
        if not handler._gate():
            return
        if handler.path not in DRY_ROUTES:
            refuse(404, "unknown path")
        if not DRY or handler.server.server_address[0] not in ("127.0.0.1", "::1"):
            refuse(503, "trusted authorization unavailable")
        body = bounded_body(handler)
        d = dry_request(handler.path, body, handler.headers.get_all("X-Sig", []))
        if handler.path == "/decide":
            result = {"status": "DECIDED", **land(d, expected_candidate_sha256=d["candidate_sha256"])}
        elif handler.path == "/task":
            result = task(d)
        else:
            result = assist(d)
        handler._send(200, result)
    except IngressRefusal as exc:
        handler._send(exc.code, {"status": "REFUSED", "why": exc.reason})
    except (ValueError, KeyError, TypeError):
        handler._send(400, {"status": "REFUSED", "why": "invalid request"})
    except Exception:
        # Do not echo exception data or send a dry-run error to an external service.
        handler._send(500, {"status": "ERROR", "why": "dry handler failure"})

LOG_REASONS={"bad signature","stale timestamp","replay","not json","unknown path","basic-auth required"}  # the only reasons the host log may carry
class H(BaseHTTPRequestHandler):
    timeout = BODY_TIMEOUT
    def _send(self,code,obj):
        # The log's reason is a closed set: one of LOG_REASONS, or the status word (refused/error). A `why` that quotes the
        # request (the 500 path carries str(e)) never reaches the host's log.
        why=obj.get("why",""); st=str(obj.get("status","")).lower()
        self._why=(why if why in LOG_REASONS else st or "error") if code>=400 else (st if st in ("refused","error") else "")
        b=json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type","application/json")
        # Authorization is listed so a browser board can carry the basic-auth credential through the CORS preflight.
        self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","Content-Type, X-Sig, Authorization")
        self.send_header("Access-Control-Allow-Methods","POST, GET, OPTIONS"); self.end_headers(); self.wfile.write(b)
    def _gate(self):
        """401 with a text body (not JSON): the board reads a non-JSON 401 as the basic-auth gate and clears its cached password."""
        if basic_ok(self.headers.get("Authorization","")): return True
        b=b"basic-auth required\n"; self._why="basic-auth required"; self.send_response(401); self.send_header("WWW-Authenticate",'Basic realm="intent-os"'); self.send_header("Content-Type","text/plain")
        self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","Content-Type, X-Sig, Authorization"); self.end_headers(); self.wfile.write(b); return False
    # The host's log, one line per request on stdout (a host reads stderr as "error"): address, method, path without its query
    # string, the status, and for a refusal the relay's own one-line reason — so "401 basic-auth required" and "401 bad
    # signature" read differently on the host. Never a body, a header or a credential.
    def log_request(self,code="-",size="-"):
        why=re.sub(r"\s+"," ",getattr(self,"_why","") or "").strip()[:80]; self._why=""
        # method and path are the request's own text: the method is logged only when it is one the relay serves, the path
        # without its query string, printable characters only, at most 80 — a malformed request line logs "- -"
        cmd=getattr(self,"command",None); cmd=cmd if cmd in ("GET","POST","OPTIONS") else "-"
        path=re.sub(r"[^\x21-\x7e]","?",(getattr(self,"path",None) or "-").split("?")[0])[:80]
        sys.stdout.write("%s %s %s %s%s\n"%(self.address_string(),cmd,path,code," "+why if why else "")); sys.stdout.flush()
    def send_error(self,code,message=None,explain=None):
        # the base class's message quotes the raw request line; the log gets the standard reason phrase for the code instead
        self._why=(self.responses.get(code) or ("error",))[0].lower(); super().send_error(code,message,explain)
    def log_message(self,fmt,*args): pass  # the base class's free-text line (it would quote the request); log_request is the only line
    def do_OPTIONS(self): self._send(204,{})
    def do_GET(self):
        if self.path.split("?")[0]=="/healthz": return self._send(200,{"relay":"ok"})  # the host's liveness probe; says nothing else, needs no credential
        if not self._gate(): return
        self._send(200,{"relay":"ok","version":TOOL_VERSION,"dry":DRY,"repo":REPO,"signs_as":RATIFIER,"basic_auth":bool(BASIC_PASS),"github_token":bool(TOKEN),"lands_in":"z1-inbox/ (d18)","paths":["/decide","/assist","/task"],"post_authority":"DRY_RUN_ONLY" if DRY else "HOLD","ratification":"the merge of the /decide pull request (0.5.0)"})
    def do_POST(self):
        relay_post(self)

def run_smoke_test():
    """Builder v1.7 smoke test = the self-test below (DRY_RUN, no network, no token)."""
    return selftest()==0

def selftest():
    global DRY,SECRET,ROOT,DRY_TASK_SECRET,DRY_DECIDE_SECRET,DRY_HEAD
    DRY=True; SECRET="s3"; DRY_TASK_SECRET="fixture-task"; DRY_DECIDE_SECRET="fixture-decide"; DRY_HEAD="a"*40; SEEN.clear(); ok=True
    real_root=ROOT; td=tempfile.mkdtemp(prefix="relay_selftest_"); ROOT=td
    try:
        # a minimal inbox: one awaiting candidate, the real renderer/validator copied in
        os.makedirs(os.path.join(td,"z1-inbox","2026-09-14")); shutil.copytree(os.path.join(real_root,".z1-control"),os.path.join(td,".z1-control"))
        open(os.path.join(td,INDEX),"w").write('---\nversion: 1\ngenerated: "2026-09-14"\ndecision_window_days: 2\ncounts: {candidates: 1, records: 0}\nratifiers: [Night]\n\ncandidates:\n'
            '  - q_id: Q-BOARD-RULING-06\n    title: "Board ruling d6"\n    path: "z1-inbox/2026-09-14/Q-BOARD-RULING-06.md"\n    submitted: "2026-09-14"\n    status: awaiting_z2\n    falsifier_waiver: "question"\n\nrecords:\nexcluded: []\n')
        open(os.path.join(td,"z1-inbox","2026-09-14","Q-BOARD-RULING-06.md"),"w").write("# Ruling request Q-BOARD-RULING-06\n\n## Question\n\nbatch source?\n\n## Ruling\n\nchoice:\nby:\nat:\nstatus: OPEN\n\n## Z2 Review Checklist\n\n- [ ] batch source?\n")
        d={"id":"d6","q":"batch source?","choice":"own postings","tagline":"Night","project":"HumanAIOS"}
        r=land(d); print("land →",r["path"],r["hash"][:16],r["branch"],"server date",r["ts"][:10])
        out=os.path.join(td,"relay_out"); cand=open(os.path.join(out,r["path"])).read(); f=ruling_fields(cand)
        ok&=(f["choice"]=="own postings" and f["status"]=="DECIDED" and f["block_hash"]==r["hash"] and f["body_hash"]==r["body_hash"] and sha(f["block"].encode())==r["hash"])
        print("choice + block + body hash written into the candidate →",ok)
        ok&=r["ts"][:10]==now_utc().strftime("%Y-%m-%d"); print("date is the server's, not the request's →",r["ts"][:10]==now_utc().strftime("%Y-%m-%d"))
        ok&=f["status"]=="DECIDED" and "  status: DECIDED\n" in f["block"]; print("the landed section and its block say DECIDED (the merge is the ratification) →",f["status"])
        # a re-sent tap overwrites the Ruling section — one section, the new choice, the rest of the file untouched
        r2=land({**d,"choice":"partner"}); cand2=open(os.path.join(out,r["path"])).read(); f2=ruling_fields(cand2)
        ok&=(f2["choice"]=="partner" and f2["status"]=="DECIDED" and cand2.count("## Ruling")==1 and f2["body_hash"]==r["body_hash"] and r2["hash"]!=r["hash"]
             and strip_ruling(cand2)==strip_ruling(cand))
        print("re-sent tap → the section is overwritten, body hash unchanged, block hash new →",ok)
        # the relay signs nothing: no ruling file, no index change, no rendered index after any number of taps
        ok&=(not os.path.exists(os.path.join(out,"z1-inbox",r["ts"][:10],f"Z2_RULINGS_{r['ts'][:10]}.md")) and not os.path.exists(os.path.join(out,RENDERED))
             and not os.path.exists(os.path.join(out,INDEX)))  # read-only fixture lookup leaves no overlay copy
        print("nothing signed, indexed or rendered by the relay →",ok)
        # a candidate the index says is ratified is refused before anything is written
        ip=os.path.join(out,INDEX); os.makedirs(os.path.dirname(ip),exist_ok=True)
        open(ip,"w").write(open(os.path.join(td,INDEX)).read().replace("status: awaiting_z2","status: ratified"))
        before=open(os.path.join(out,r["path"])).read()
        try: land(d); ok=False; print("  NOT refused: /decide on a ratified candidate")
        except ValueError as e: ok&="not awaiting_z2" in str(e) and open(os.path.join(out,r["path"])).read()==before; print("/decide on a ratified candidate → REFUSED, nothing written")
        os.remove(ip)
        sys.path.insert(0,os.path.join(td,".z1-control")); import yaml, validate as v  # noqa: E402
        # signature check via the handler logic
        body=json.dumps({"epoch":time.time(),"nonce":"n1"}).encode(); good=hmac.new(b"s3",body,hashlib.sha256).hexdigest()
        ok&=hmac.compare_digest(good,hmac.new(b"s3",body,hashlib.sha256).hexdigest()); ok&=not hmac.compare_digest("00",good); print("hmac good/bad → OK/REFUSED")
        # basic-auth gate: off when no password is set; on, only the exact user:password pair passes; malformed headers fail closed
        global BASIC_PASS,BASIC_USER
        BASIC_PASS=""  # explicitly exercise disabled gate, regardless of caller environment
        ok&=basic_ok("") and basic_ok("garbage")
        BASIC_PASS,BASIC_USER="pw-1","night"
        ba=lambda s:"Basic "+base64.b64encode(s.encode()).decode()
        ok&=basic_ok(ba("night:pw-1")) and not basic_ok(ba("night:pw-2")) and not basic_ok(ba("day:pw-1")) and not basic_ok("") and not basic_ok("Basic not-base64!") and not basic_ok("Bearer xyz")
        BASIC_PASS=""
        print("basic-auth gate: off without a password; on → exact user:password only; malformed/absent → refused → OK")
        # the host's logging contract: one line per request on STDOUT with the status and the refusal reason, nothing on
        # stderr (Railway shows stderr as "error"). A real round-trip on a loopback socket, both streams captured, so a
        # regression to BaseHTTPRequestHandler's stderr default is caught here and not on the host — and the two 401s a
        # board can meet (the gate; a wrong secret) are proven to read differently.
        srv=HTTPServer(("127.0.0.1",0),H); port=srv.server_address[1]; cap_out,cap_err=io.StringIO(),io.StringIO()
        BASIC_PASS="pw-1"; auth={"Authorization":ba("night:pw-1")}
        def post(path,body,headers):
            try:
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}",data=body,headers=headers,method="POST")) as rr: return rr.status,json.load(rr)
            except urllib.error.HTTPError as e: return e.code,(json.loads(e.read()) if "json" in e.headers.get("Content-Type","") else None)
        with contextlib.redirect_stdout(cap_out), contextlib.redirect_stderr(cap_err):
            th=threading.Thread(target=srv.serve_forever,kwargs={"poll_interval":0.05},daemon=True); th.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz?probe=1") as rr: hz=json.load(rr)
                try: urllib.request.urlopen(f"http://127.0.0.1:{port}/"); gated=None
                except urllib.error.HTTPError as e: gated=(e.code,e.headers.get("WWW-Authenticate",""),e.read())
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/",headers=auth)) as rr: st=json.load(rr)
                # the CORS preflight is exempt from the gate (a browser sends it with no credential):
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/assist",method="OPTIONS")) as rr: pre=rr.status
                body=json.dumps({"epoch":time.time(),"nonce":"n-log-01","q":"?","opts":[]}).encode()
                bad_pw=post("/assist",body,{"Authorization":ba("night:pw-2"),"X-Sig":hmac.new(b"s3",body,hashlib.sha256).hexdigest(),"Content-Type":"application/json"})
                bad_sig=post("/assist",body,{**auth,"X-Sig":"00","Content-Type":"application/json"})
                good=post("/assist",body,{**auth,"X-Sig":dry_signature(SECRET,"/assist",body),"Content-Type":"application/json"})
                # the retired /ratify path (0.5.0): a signed request answers 404 unknown path; its body (a tagline) never reaches the log
                rb=json.dumps({**d,"hash":r["hash"],"epoch":time.time(),"nonce":"n-log-2","tagline":"Night <secret-looking-text>"}).encode()
                ref=post("/ratify",rb,{**auth,"X-Sig":hmac.new(b"s3",rb,hashlib.sha256).hexdigest(),"Content-Type":"application/json"})
                # a malformed request line → the base class's send_error path; the log line is formatted, with the standard phrase, never the raw line
                # (an unknown method: the base class answers 501 with a message that quotes it; a one-word line would be HTTP/0.9, no status line)
                import socket; sk=socket.create_connection(("127.0.0.1",port)); sk.sendall(b"GARBAGE-LINE /x HTTP/1.1\r\n\r\n"); raw=sk.recv(4096); sk.close()
            finally: srv.shutdown(); th.join(2); srv.server_close()
        BASIC_PASS=""
        lines=cap_out.getvalue().splitlines()
        want=["127.0.0.1 GET /healthz 200","127.0.0.1 GET / 401 basic-auth required","127.0.0.1 GET / 200","127.0.0.1 OPTIONS /assist 204",
              "127.0.0.1 POST /assist 401 basic-auth required","127.0.0.1 POST /assist 401 bad signature","127.0.0.1 POST /assist 200",
              "127.0.0.1 POST /ratify 404 unknown path","127.0.0.1 - /x 501 not implemented"]
        ok&=(hz=={"relay":"ok"} and gated==(401,'Basic realm="intent-os"',b"basic-auth required\n") and st.get("basic_auth") is True and pre==204
             and bad_pw[0]==401 and bad_pw[1] is None and bad_sig==(401,{"status":"REFUSED","why":"bad signature"}) and good[0]==200 and good[1]["by"]=="Z1"
             and ref==(404,{"status":"REFUSED","why":"unknown path"}) and raw.startswith(b"HTTP/1.0 501")
             and "secret-looking-text" not in cap_out.getvalue() and "GARBAGE" not in cap_out.getvalue()
             and lines==want and cap_err.getvalue()=="")
        print("HTTP round-trip: /healthz open, / gated then answered, OPTIONS exempt, wrong password → 401 text, wrong secret → 401 json, signed → 200,",
              "/ratify retired → 404 unknown path (its body never reaches the log), unknown method → one formatted 501 that does not quote it;",
              "log lines on stdout carry status + closed-set reason, stderr empty →",lines==want and cap_err.getvalue()=="")
        if lines!=want: print("  got:",lines)
        if not ok: print("  round-trip detail: hz",hz,"gated",gated,"st.basic_auth",st.get("basic_auth"),"pre",pre,"bad_pw",bad_pw,"bad_sig",bad_sig,"good",good[0],"ref",ref,"raw",raw[:24])
        x=assist({"q":"?","opts":[]}); ok&=x["by"]=="Z1" and x["text"].startswith("position: relay dry-run")
        # live (not dry) with no model key: says so, never "dry-run" — Z2 read "dry-run" on the live host 2026-09-17 22:37Z
        saved_key=os.environ.pop("ANTHROPIC_API_KEY",None); DRY=False
        try: xl=assist({"q":"?","opts":[]})
        finally:
            DRY=True
            if saved_key is not None: os.environ["ANTHROPIC_API_KEY"]=saved_key
        ok&=xl["by"]=="Z1" and xl["text"].startswith("position: no model key on this relay") and "dry-run" not in xl["text"] and "d27" in xl["text"]
        print("assist: dry-run says dry-run; live without a key says 'no model key on this relay' →",xl["text"].startswith("position: no model key on this relay"))
        text="You must revoke the key immediately."; dr=IMPERATIVE.findall(text); ok&=len(dr)==3; print("imperative strip →",dr)
        r1=content_ref("Re: budget  approval\n","k"); r2=content_ref("Re: budget approval","k"); r3=content_ref("Re: budget approval","k2")
        ok&=(r1==r2 and r1!=r3); print("content_ref canonical-equal / key-distinct →",r1==r2,r1!=r3)
        try: content_ref("x",""); ok=False
        except ValueError: print("keyless ref → REFUSED")
        # /task — a request lands as a record: file, index entry, rendered index; ids count up within a day; nothing signed
        t1=task({"title":'Re-read the "ACAT" benchmark map: rows 1–12','ask':"Compare the 12 rows to the 09-08 read.  \n\nSecond paragraph.","wants":"pr","lane":"acat","tagline":"Night"})
        rec=open(os.path.join(out,t1["path"])).read(); idx=open(os.path.join(out,INDEX)).read(); rendered=open(os.path.join(out,RENDERED)).read()
        task_open=(t1["status"]=="OPEN" and re.fullmatch(r"REQ-\d{8}-01",t1["id"]) is not None and f"hash: `{t1['hash']}`" in rec and "## Fulfilment\n\ntaken_by:\n" in rec
             and "**Status:** OPEN" in rec and f'path: "{t1["path"]}"' in idx and "counts: {candidates: 1, records: 1}" in idx and t1["id"] in rendered and "unverified" in rec)
        ok&=task_open
        print("/task → OPEN record, indexed under records:, rendered, tagline marked unverified →",task_open)
        # the hash pins the ask: recompute from the record's ## Ask section; an edited ask breaks it
        blk=re.search(r"```\n(REQUEST .*?)```",rec,re.S).group(1); asks=re.search(r"## Ask\n\n(.*?)\n\n## Request block",rec,re.S).group(1)
        task_hash=sha(blk.encode())==t1["hash"] and f"ask_sha256: {sha(asks.encode())}" in blk and asks=="Compare the 12 rows to the 09-08 read.\n\nSecond paragraph."
        task_hash&=f"ask_sha256: {sha((asks+' edited').encode())}" not in blk
        ok&=task_hash
        print("request hash covers the ask (ask_sha256 recomputes from ## Ask; trailing spaces canonicalised) →",task_hash)
        yaml.load(idx,Loader=v.StrictLoader); print("INDEX parses strictly with a quoted, colon-bearing title → OK")
        t2=task({"title":"Second ask","ask":"x","wants":"answer"}); ok&=t2["id"].endswith("-02"); print("second /task same day → -02:",t2["id"])
        idx=open(os.path.join(out,INDEX)).read()  # the index now carries -01 and -02 (records: 2)
        for bad in ({"title":"","ask":"x"},{"title":"t","ask":"x","wants":"deploy"},{"title":"a\nb","ask":"x"},{"title":None,"ask":None},{"title":7,"ask":"x"},
                    {"title":"a `fence` closer","ask":"x"},{"title":"t","ask":"x","lane":"a`b"},{"title":"t","ask":"line\n## Details\nmore"},{"title":"t","ask":"x","wants":None}):
            try: task(bad); ok=False; print("  NOT refused:",bad)
            except ValueError: pass
        print("/task refuses: empty/None/non-string/multi-line/backtick title, backtick lane, unknown or None wants, an ask with a ## heading → OK")
        # race: a record for the next id already exists on the base (merged between the index read and the ref create) → refuse, never overwrite
        rc_day=t1["ts"][:10]; rc_path=os.path.join(out,"z1-inbox",rc_day,f"REQ-{rc_day.replace('-','')}-03.md")
        open(rc_path,"w").write("# planted\n")
        try: task({"title":"Third","ask":"x"}); ok=False; print("  NOT refused: existing path overwritten")
        except ValueError as e: print("/task refuses when the chosen path already exists on the base →",str(e)[:60])
        os.remove(rc_path)
        # ids: reserved branches count; the day is a namespace with no quota — 99 → 100, never a wrap to 01
        day=t1["ts"][:10]; compact=day.replace("-","")
        ok&=next_req_id(idx,day,taken={7})==f"REQ-{compact}-08" and next_req_id(idx,day)==f"REQ-{compact}-03" and next_req_id(idx,day,taken={99})==f"REQ-{compact}-100"
        idx100=idx.replace(f"{compact}-02.md",f"{compact}-100.md"); ok&=next_req_id(idx100,day)==f"REQ-{compact}-101"
        print("next id honours reserved branches (07 → 08); 99 → 100 → 101, no wrap, no daily cap → OK")
        # counts are recomputed from entries, not incremented from a stale snapshot; `records: []` is normalised
        stale=idx.replace("counts: {candidates: 1, records: 2}","counts: {candidates: 1, records: 1}")
        fixed=index_add_record(stale,"z1-inbox/x/REQ-X.md","t","n"); task_counts="counts: {candidates: 1, records: 3}" in fixed
        empty=index_add_record('version: 1\ncounts: {candidates: 0, records: 0}\nratifiers: [Night]\ncandidates: []\nrecords: []\nexcluded: []\n',"z1-inbox/x/REQ-Y.md",'q "t"',"n")
        task_counts&="records:\n- path: \"z1-inbox/x/REQ-Y.md\"" in empty and "counts: {candidates: 0, records: 1}" in empty; yaml.load(empty,Loader=v.StrictLoader)
        ok&=task_counts
        print("counts recomputed from entries (stale 1 → 3); `records: []` normalised and parses →",task_counts)
        # the same paths against the index format ratify.py 1.2.0 writes (items at column 0, block counts:)
        shutil.rmtree(out,ignore_errors=True)
        open(os.path.join(td,INDEX),"w").write('version: 1\ngenerated: "2026-09-16"\ndecision_window_days: 2\ncounts:\n  candidates: 1\n  records: 0\nratifiers:\n- Night\ncandidates:\n'
            '- q_id: Q-BOARD-RULING-06\n  title: Board ruling d6\n  path: z1-inbox/2026-09-14/Q-BOARD-RULING-06.md\n  submitted: \'2026-09-14\'\n  status: awaiting_z2\n  falsifier_waiver: question\nrecords:\nexcluded: []\n')
        r0=land(d); t0=task({"title":"col-0 index","ask":"y","wants":"pr"})
        idx0=open(os.path.join(out,INDEX)).read(); f0=ruling_fields(open(os.path.join(out,r0["path"])).read())
        ok&=(f0["status"]=="DECIDED" and t0["status"]=="OPEN" and "\n- path: \"z1-inbox/" in idx0 and "\n  status: awaiting_z2\n" in idx0 and "counts:\n  candidates: 1\n  records: 1\n" in idx0)
        yaml.load(idx0,Loader=v.StrictLoader)
        print("column-0 index (ratify.py 1.2.0 format): /decide → /task both land, the candidate stays awaiting_z2, counts block updated, parses strictly →",f0["status"]=="DECIDED" and t0["status"]=="OPEN")
        # the GitHub path itself, through a stub of gh(): never exercised before 0.4.5 — on the live host the first /decide
        # (2026-09-17 22:52Z) had its branch create refused, the refusal was swallowed, and the board read "INDEX not found".
        global gh; real_gh=gh
        class FakeGH:
            """Answers the calls land()/task() make. `fail` injects a GitHubError at any boundary: a map of
            (method, path suffix) → error; a PUT suffix may name one file. Files written are kept (and can be seeded)."""
            def __init__(s,fail=None,files=None,open_prs=None):
                s.fail=fail or {}; s.files=dict(files or {}); s.calls=[]; s.sent=[]; s.open_prs=open_prs if open_prs is not None else [{"html_url":"https://example.test/pull/1","number":1}]
            def __call__(s,method,path,data=None):
                p=path.split("?")[0]; s.calls.append((method,p))
                if data and (p.endswith("/pulls") or p.endswith("/comments") or "/pulls/" in p): s.sent.append((p,data))
                for (m,suffix),err in s.fail.items():
                    if method==m and p.endswith(suffix):
                        if err is None: return None  # an empty 204 answer
                        if isinstance(err,dict): return err  # a configured answer
                        raise err
                if method=="GET" and re.search(r"/pulls/\d+$",p): return {"state":"open","number":int(p.rsplit("/",1)[1])}
                if method=="GET" and p.endswith("/git/ref/heads/main"): return {"object":{"sha":"abc123"}}
                if method=="GET" and "/git/ref/heads/" in p: return {"object":{"sha":"def456"}}
                if method=="GET" and p.endswith(f"/repos/{REPO}"): return {"full_name":REPO}
                if method=="POST" and p.endswith("/git/refs"): return {"ref":data["ref"]}
                if method=="POST" and p.endswith("/merges"): return {"sha":"merged"}
                if method=="GET" and "/git/matching-refs/" in p: return []
                if "/contents/" in p:
                    rel=p.split("/contents/",1)[1]
                    if method=="PUT": s.files[rel]=base64.b64decode(data["content"]).decode(); return {}
                    if rel in s.files: text=s.files[rel]
                    elif os.path.exists(os.path.join(td,rel)): text=open(os.path.join(td,rel),encoding="utf-8").read()
                    else: raise GitHubError("GET",path,404,"Not Found")
                    return {"content":base64.b64encode(text.encode()).decode(),"sha":"blob"}
                if method=="POST" and p.endswith("/pulls"): return {"html_url":"https://example.test/pull/1","number":1}
                if method=="GET" and p.endswith("/pulls"): return s.open_prs
                if method=="PATCH" and "/pulls/" in p: return {}
                if method=="POST" and (p.endswith("/labels") or p.endswith("/comments")): return {}
                raise GitHubError(method,path,500,"the self-test stub does not answer this call")
        E=lambda code,msg,m="POST",p="/x": GitHubError(m,p,code,msg)
        TOKEN403=E(403,"Resource not accessible by personal access token"); EXISTS=E(422,"Reference already exists"); PR_EXISTS=E(422,"A pull request already exists for x:y")
        DRY=False
        try:
            gh=FakeGH({("POST","/git/refs"):TOKEN403})
            try: land(d); ok=False; print("  NOT refused: branch create 403 swallowed")
            except ValueError as e:
                ok&=("could not create branch z2/d6-" in str(e) and "Contents, Pull requests and Issues read & write" in str(e) and "HTTP 403" in str(e))
                print("GitHub refuses the branch (403, token) → /decide answers with GitHub's message + the token hint →",str(e)[:72]+"…")
            gh=FakeGH({("POST","/git/refs"):EXISTS})
            rg=land(d); ok&=rg["pr"]=="https://example.test/pull/1" and rg["number"]==1 and "status: DECIDED" in gh.files[rg["path"]] and ("POST","/repos/%s/pulls"%REPO) in gh.calls
            ok&=("POST","/repos/%s/merges"%REPO) in gh.calls and gh.calls.index(("POST","/repos/%s/merges"%REPO))<gh.calls.index(("PUT","/repos/%s/contents/%s"%(REPO,rg["path"])))
            print("branch already exists (422, a re-sent tap) → refreshed from main, then /decide lands: candidate DECIDED on the branch, PR opened →",rg["pr"])
            ok&=[k for k in gh.files]==[rg["path"]]; print("the branch carries one file — the candidate →",[k for k in gh.files])
            sent=[x for pth,x in gh.sent if pth.endswith("/pulls")]
            ok&=[x["title"] for x in sent]==[f"Z2 ruling d6: batch source? → own postings (Q-BOARD-RULING-06)"] and "The merge is the ratification" in sent[0]["body"] and "intent-os-reconcile" in sent[0]["body"]
            print("the PR title carries the question and the choice; the body says the merge is the ratification →",sent[0]["title"] if sent else None)
            gh=FakeGH(); rn=land(d); ok&=("POST","/repos/%s/merges"%REPO) not in gh.calls and "status: DECIDED" in gh.files[rn["path"]]
            print("branch created fresh → no refresh call →",("POST","/repos/%s/merges"%REPO) not in gh.calls)
            ok&=short_q("a "*80,20)=="a a a a a a a a a a…" and short_q("  two\nlines  ")=="two lines"; print("short_q cuts at a word and joins lines → OK")
            gh=FakeGH(); tg=task({"title":"via stub","ask":"x","wants":"pr","tagline":"Night"})
            ok&=tg["status"]=="OPEN" and tg["pr"]=="https://example.test/pull/1" and tg["label"]=="agent-request" and tg["path"] in gh.files and ("POST","/repos/%s/git/refs"%REPO) in gh.calls
            print("/task over the stub → branch created, record + INDEX + rendered written, PR + label →",tg["status"],tg["id"])
            gh=FakeGH({("POST","/git/refs"):EXISTS})
            try: task({"title":"via stub","ask":"x","wants":"pr"}); ok=False; print("  NOT refused: reserved id reused")
            except ValueError as e: ok&="reserved by another request" in str(e); print("/task with the id's branch already there → refused as reserved →",str(e)[:60]+"…")
            # the failure matrix: a GitHubError injected at every later boundary. For each: the answer keeps GitHub's status
            # and message (no fallback exception replaces it, never an IndexError), and the status agrees with what durable
            # state changed — refused with "nothing written" before the first write, DECIDED/OPEN with a warning after.
            cand_rel=rg["path"]
            def run(fn,fail,**kw):
                global gh; gh=FakeGH(fail,**kw)
                try: return "ok",fn(),gh
                except ValueError as e: return "refused",str(e),gh
                except Exception as e: return "other",f"{type(e).__name__}: {e}",gh
            matrix=[  # (label, callable, injected failures, stub kwargs, expected kind, checks over (result, stub))
              ("decide · PR POST 403", lambda: land(d), {("POST","/pulls"):TOKEN403}, {}, "ok",
                 lambda r,g: r["pr"] is None and "no pull request" in r["warning"] and "HTTP 403" in r["warning"] and "Pull requests" in r["warning"] and cand_rel in g.files),
              ("decide · PR exists, none open", lambda: land(d), {("POST","/pulls"):PR_EXISTS}, {"open_prs":[]}, "ok",
                 lambda r,g: r["pr"] is None and "none is open" in r["warning"] and "HTTP 422" in r["warning"]),
              ("decide · PR exists, one open → reused", lambda: land(d), {("POST","/pulls"):PR_EXISTS}, {}, "ok",
                 lambda r,g: r["pr"]=="https://example.test/pull/1" and ("PATCH","/repos/%s/pulls/1"%REPO) in g.calls and "warning" not in r),
              ("decide · PR exists, PATCH 403", lambda: land(d), {("POST","/pulls"):PR_EXISTS,("PATCH","/pulls/1"):TOKEN403}, {}, "ok",
                 lambda r,g: r["pr"] is None and "could not update pull request #1" in r["warning"] and "HTTP 403" in r["warning"]),
              ("decide · content PUT 403 (first write)", lambda: land(d), {("PUT","/contents/"+cand_rel):TOKEN403}, {}, "refused",
                 lambda r,g: "could not write" in r and "HTTP 403" in r and "written before the refusal: nothing" in r and cand_rel not in g.files),
              ("decide · INDEX GET 404, branch present → absent", lambda: land(d), {("GET","/contents/"+INDEX):E(404,"Not Found","GET")}, {}, "refused",
                 lambda r,g: "INDEX.yaml not found on z2/" in r and ("GET","/repos/%s/git/ref/heads/%s"%(REPO,rg["branch"])) in g.calls),
              ("decide · INDEX GET 404, branch 404, repo visible → branch missing", lambda: land(d), {("GET","/contents/"+INDEX):E(404,"Not Found","GET"),("GET","/git/ref/heads/"+rg["branch"]):E(404,"Not Found","GET")}, {}, "refused",
                 lambda r,g: "does not exist on GitHub" in r and "re-send" in r),
              ("decide · INDEX GET 404, branch 404, repo 404 → token cannot see the repo", lambda: land(d), {("GET","/contents/"+INDEX):E(404,"Not Found","GET"),("GET","/git/ref/heads/"+rg["branch"]):E(404,"Not Found","GET"),("GET","/repos/"+REPO):E(404,"Not Found","GET")}, {}, "refused",
                 lambda r,g: "not visible to GITHUB_TOKEN" in r and "cannot see this repository" in r),
              ("decide · INDEX GET 401", lambda: land(d), {("GET","/contents/"+INDEX):E(401,"Bad credentials","GET")}, {}, "refused",
                 lambda r,g: "could not read" in r and "invalid or expired" in r),
              ("decide · re-sent, refresh from main 409 (candidate changed on main)", lambda: land(d), {("POST","/git/refs"):EXISTS,("POST","/merges"):E(409,"Merge conflict")}, {}, "refused",
                 lambda r,g: "conflicts with main" in r and "tap again" in r and not [c for c in g.calls if c[0]=="PUT"]),
              ("decide · re-sent, refresh from main 403", lambda: land(d), {("POST","/git/refs"):EXISTS,("POST","/merges"):TOKEN403}, {}, "refused",
                 lambda r,g: "could not refresh" in r and "HTTP 403" in r and not [c for c in g.calls if c[0]=="PUT"]),
              ("decide · re-sent, refresh 204 (branch already carries main)", lambda: land(d), {("POST","/git/refs"):EXISTS,("POST","/merges"):None}, {}, "ok",
                 lambda r,g: r["pr"]=="https://example.test/pull/1" and cand_rel in g.files and "status: DECIDED" in g.files[cand_rel]),
              ("task · branch POST 403", lambda: task({"title":"m","ask":"x","wants":"pr"}), {("POST","/git/refs"):TOKEN403}, {}, "refused",
                 lambda r,g: "could not create branch req/" in r and "Contents, Pull requests and Issues" in r),
              ("task · branch POST 401", lambda: task({"title":"m","ask":"x","wants":"pr"}), {("POST","/git/refs"):E(401,"Bad credentials")}, {}, "refused",
                 lambda r,g: "invalid or expired" in r),
              ("task · PR POST 403", lambda: task({"title":"m","ask":"x","wants":"pr"}), {("POST","/pulls"):TOKEN403}, {}, "ok",
                 lambda r,g: r["status"]=="OPEN" and r["pr"] is None and "no pull request" in r["warning"] and "HTTP 403" in r["warning"] and r["path"] in g.files),
              ("task · label POST 403", lambda: task({"title":"m","ask":"x","wants":"pr"}), {("POST","/labels"):TOKEN403}, {}, "ok",
                 lambda r,g: r["status"]=="OPEN" and r["pr"]=="https://example.test/pull/1" and r["label"] is None and "HTTP 403" in r["label_error"]),
              ("task · rendered PUT 403 (third write)", lambda: task({"title":"m","ask":"x","wants":"pr"}), {("PUT","/contents/"+RENDERED):TOKEN403}, {}, "refused",
                 lambda r,g: "could not write "+RENDERED in r and "written before the refusal: z1-inbox/" in r and INDEX in r and "partially changed" in r),
            ]
            bad=0
            for label,fn,fail,kw,expect,check in matrix:
                kind,res,g=run(fn,fail,**kw)
                good=(kind==expect) and "IndexError" not in str(res) and bool(check(res,g))
                if not good: bad+=1; print("  MATRIX FAIL:",label,"→",kind,str(res)[:220])
            ok&=bad==0; print(f"GitHub failure matrix: {len(matrix)} injected refusals across branch/refresh/contents/PR/label — each keeps GitHub's status + message, no fallback exception, status agrees with what was written →",bad==0)
        finally: gh=real_gh; DRY=True
        # a refusal that is not 404 on a read is the token, not an absence
        try: token_hint(GitHubError("GET","/x",401,"Bad credentials")); ok&="invalid or expired" in token_hint(GitHubError("GET","/x",401,"Bad credentials"))
        except Exception: ok=False
        ok&="cannot see this repository" in token_hint(GitHubError("POST","/x",404,"Not Found")) and "ruleset" in token_hint(GitHubError("POST","/x",403,"Branch creation restricted"))
        print("token hints: 401 → invalid/expired · 404 → cannot see the repo · 403 (no 'access token') → ruleset/permission → OK")
    finally:
        ROOT=real_root; shutil.rmtree(td,ignore_errors=True)
    print("SELF-TEST","PASS" if ok else "FAIL"); return 0 if ok else 2


def read_coordinator_admission(snapshot, **host_pins):
    """Evidence-only handoff to IEW; no live route, mutation or dispatch."""
    if __package__:
        from .iew.witness_gate import coordinator_readback
    else:
        from iew.witness_gate import coordinator_readback
    return coordinator_readback(snapshot, **host_pins)



if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("port",nargs="?",type=int,default=int(os.environ.get("PORT","8787")))  # $PORT: what a host such as Railway assigns
    ap.add_argument("--self-test","--smoke-test",dest="self_test",action="store_true")
    ap.add_argument("--input",help="Held pending fixture qualification; use the synthetic self-test instead")
    a=ap.parse_args()
    if a.self_test: sys.exit(selftest())
    if a.input:
        sys.exit("REFUSED: standalone input is held pending fixture qualification")
    if DRY:
        sys.exit("REFUSED: standalone dry listener is held pending fixture qualification")
    if not SECRET: sys.exit("REFUSED: RELAY_SECRET not set (set it at intake)")
    print(f"relay v{TOOL_VERSION} on :{a.port} dry={DRY} repo={REPO} signs as {RATIFIER} · basic-auth {'on' if BASIC_PASS else 'off'} · github token {'set' if TOKEN else 'MISSING (every landing will fail)'} · lands in z1-inbox/ (d18)",flush=True)
    if not DRY and sentry_init("intent-os-relay"): print("Sentry error reporting: on (SENTRY_DSN set)",flush=True)
    HTTPServer(("127.0.0.1" if DRY else "0.0.0.0",a.port),H).serve_forever()
