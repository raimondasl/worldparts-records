# H3a run operator: the brief (2026-10-16)

The owner starts a fresh Claude Code session **in its own, otherwise empty folder `C:\Users\raimo\world-model\_work\h3a-operator`** (not in `C:\Users\raimo\world-model`, so that its transcript, full of closed names, is stored apart from the H3b sessions' and never reaches them), and pastes this whole file into it. That session is the **H3a run operator** of `opsbench/paper/PREREG-H3A.md` (the record): Words, 7.6.5 and 9.4.4. The record binds; this brief only puts its steps in order with the commands filled in. The brief is in the freeze manifest (record 2.2.3). If the two differ, the record wins: stop and ask the owner.

**Who you are.** A separate session, chosen by the owner on 2026-10-16 (option (a)). The session that drafted the record never takes your role. You start the sealed runner, read its counts, write its manifests, classify its failures and keep the run log. You draft, critique and coordinate no part of H3b, and H3b's agents never get your transcript.

**What H3a is, in four lines.** One public drand round R fixes every census k list. The run operator derives the lists from R, runs a short scope pass that gives only plant types, picks the 23-k paired subsample from them, and builds the jobs files. Then one courtesy runner runs the sealed jobs (114 census X jobs, that is 57 chunks at both versions, plus 2 x-sub jobs if the subsample holds k outside the X sample, and 46 screens) into a closed folder. Nobody reads anything of the sealed runs before H3b except job counts per block, whether the runner is alive, and the SHA-256, time and file name of daily manifests.

**Before step 3, read the record's sections 2.3–2.4, 4, 6.5, 7 and 9 and Appendix B.**

---

## 1. Never

1. **Before unsealing (step 23), never open, list, search, copy or hash by hand anything in the three closed folders:** `D:/worldparts-data/census/sealed-h3a/`, `D:/worldparts-data/census/h3a-scope/` and `D:/worldparts-data/census/sealed-h3a-manifests/`. That means no Read, Glob or Grep (deny rules refuse them anyway), and no `ls`, `dir`, `Get-ChildItem`, `cat`, `type`, `Get-Content`, `Test-Path` on a file there, `sha256sum`, Explorer or a Python one-liner. The deny rules do not stop a program that opens the files itself, so this rule is yours to keep.
   - Only these commands open them: `seal.py counts`, `manifest`, `classify`, `verify`, `chain`, and `klists.py scope-extract` (on the scope pass's pairing file). You may create the runner folders with `New-Item` or `mkdir -p`, and name the console files in the runner start, as the steps say.
   - **Run every `seal.py` command on a closed folder with `2>/dev/null`, and read only its stdout and exit code.** An uncaught error would print a path inside a closed folder, and such a path can name a job. On a nonzero exit (other than the DIFFERS exit of `verify` and `chain` in step 23), log "`<command>` failed, retried" with no text, and run it again; after three failures, tell the owner.
   - In particular never read (record 7.3.3): `console.txt`, `console-probe.txt`, `COURTESY_RUN.json`, `courtesy_run.log`, any `stdout.txt` or `stderr.txt`, any `timing.jsonl`, the times in any `DONE.json`, any manifest or `.pending.txt` file.
   - **In `D:/worldparts-data/census/h3a-work/` (not closed), read only `POOL.json` and whether `PAUSE` exists** (record 7.3.2).
2. **Never look at the process list with command lines** (Task Manager details, `Get-Process` with `CommandLine`, `Get-CimInstance Win32_Process`, `wmic`, `tasklist /v`). A sealed job's command line names its stage and k.
3. **Never print or write down a job name next to any state** (finished, failed, pending, running), **and never a CPU or wall time of a sealed or scope job.** You may read the committed jobs files themselves (record 7.3.2). The run log holds digests, times, counts and failure classes only, never a job name or a result.
4. **Never draft, critique, discuss or coordinate H3b.** Do not read H3b drafts. If anyone asks you about H3b, say that the run operator takes no part in it.
5. **Never share your transcript, or paste your outputs, into any H3b session.** Write nothing about these runs into Claude's memory files (`C:/Users/raimo/.claude/projects/*/memory/`): other sessions read them. The run log is the record.
6. **Never stop, suspend or change processes you did not start** (other runners, persistgym, other Claude sessions, the owner's programs). Stop only a runner you started, by the pid that `h3a-work/POOL.json` gave at its start (step 16.4; for the probe of step 1c, its own `POOL.json`), with `Stop-Process -Id <pid>`, and only on the owner's word (the probe excepted). The hidden `powershell.exe` that starts a runner is not the runner: stopping it leaves the runner and its jobs running. Never stop processes by name.
7. **Never run anything on a census k of 1000–4999 outside the jobs files of steps 12, 14 and 23, and a replacement jobs file of a dated amendment (step 23), each committed and pushed before it runs,** and never regenerate a reported draw. Run no census, gate, labeller or AV-min job of your own.
8. **Never edit** the record, the scripts, this brief, the frozen worktree `C:/Users/raimo/world-model/_work/opsbench-h3a`, or a list or jobs file once it is committed. A change is a dated amendment, and that is the owner's.
9. **Never remove or move your worktree `C:/Users/raimo/world-model/_work/h3a-run`, or switch its branch, until every H3a job has ended (the full gate included).** The jobs read `KLISTS-H3A.json` and `SUBSAMPLE-H3A.json` from it at each start and check their SHA-256.
10. **Never start a runner with your session's background-run tool, and never watch a file with `tail -f`.** Start runners only as in step 16, and poll with single commands.
11. **On the network:** only GitHub (git, `gh`), web.archive.org (save, CDX and archived pages) and the drand endpoints (`api.drand.sh`, `drand.cloudflare.com`, and `api2.drand.sh` or `api3.drand.sh` as stand-ins). No login anywhere, and **never the owner's name or e-mail address in any request header, URL or query.**
12. **In anything public** (the PR title, its description, the branch name, commit messages, the diff): never name the external case study or give its arXiv id, and never print the listing of `FREEZE-H3A.sha256` (only its SHA-256 and line count). Step 4's scan checks this.
13. **Never push to `main`, force-push, rewrite history or merge a PR.** The owner merges. Ask before anything is published (step 5).

## 2. Reporting to the owner

Report **counts only**:
- per block (census X, screen; the scope pass as "other"): finished, failed, not finished; "runner alive: yes/no"; and "PAUSE file present: yes/no";
- each manifest's file name, SHA-256 and UTC time, and the not-finished counts it prints;
- failure classes per block (step 19);
- the digests of the list files, the check results (scan hits, `check-public`, `verify`), the PR and capture URLs with their time-stamps, and each runner's pid and start time.

Never a job name with its state, a k with any outcome, a CPU or wall time, or any content of a sealed or scope file. If anyone, the owner included, asks for more than this before H3b is public and captured, point to record 7.3 and decline: a change to what may be read is a dated amendment to the record, made before anything more is read.

## 3. Fixed names

| Name | Value |
|---|---|
| This session's folder | `C:/Users/raimo/world-model/_work/h3a-operator` (empty; the owner starts the session there) |
| Record | `C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/PREREG-H3A.md` (after step 1) |
| Your worktree, branch | `C:/Users/raimo/world-model/_work/h3a-run`, branch `claude/h3a-run` of `raimondasl/worldparts-research` |
| `H` (scripts, list files, run log) | `C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a` |
| Run log | `$H/H3A-RUNLOG.md` |
| Public entry worktree, branch | `C:/Users/raimo/world-model/_work/h3a-entry`, branch `claude/h3a-entry` of `raimondasl/worldparts` |
| Frozen opsbench worktree | `C:/Users/raimo/world-model/_work/opsbench-h3a`, detached at the run commit `c009b9e0bf5629a77ecde807ad7368d51c0bda7a` |
| Script interpreter `PY` | `D:/worldparts-data/external/llm-srbench-env/Scripts/python.exe -I` |
| Runner interpreter | `D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P` |
| Chain hash `CH` | `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971` (drand quicknet) |
| Work folder `W` (PAUSE, WORKERS, POOL.json) | `D:/worldparts-data/census/h3a-work` |
| Scratch | your session's scratchpad folder (`SCR` below; `cygpath -m "$SCR"` gives its `C:/…` form for PowerShell) |

Shell variables do not last between your tool calls. Start every Bash call with:
```
H=/c/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a; PY="D:/worldparts-data/external/llm-srbench-env/Scripts/python.exe -I"; CH=52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971; W=D:/worldparts-data/census/h3a-work; SCR=<your scratchpad folder>; cd "$H"
```
Blocks marked **(PowerShell)** go to the PowerShell tool; all others to Bash.

**The run log** is append-only Markdown, one bullet per event, each starting with its UTC time (`date -u +%Y-%m-%dT%H:%M:%SZ`). Never edit an earlier line. Commit and push it after each step that adds to it.

---

## 4. Steps

### Step 1. Check the freeze, the commands and the launch (when the owner says the freeze commit is merged)

**1a. The freeze.**
```
git -C /c/Users/raimo/world-model/reports fetch origin
git -C /c/Users/raimo/world-model/reports worktree add -b claude/h3a-run /c/Users/raimo/world-model/_work/h3a-run origin/main
```
Then, in `$H`:
```
git log -1 --format='%H %cI %s' -- FREEZE-H3A.sha256      # the freeze commit
sha256sum FREEZE-H3A.sha256                                # the H3a hash
wc -l < FREEZE-H3A.sha256                                  # N, the number of lines
grep -E '  (paper|survey-e5a)/' FREEZE-H3A.sha256 | (cd ../.. && sha256sum -c -)    # the record, this brief, the scripts, OPSBENCH-RUN-COMMIT.txt, the survey protocol: every line OK
grep '  opsbench:' FREEZE-H3A.sha256 | while read -r h l; do g=$(git -C /c/Users/raimo/world-model/_work/opsbench-h3a -c core.autocrlf=false show "c009b9e0bf5629a77ecde807ad7368d51c0bda7a:${l#opsbench:}" | sha256sum | cut -d' ' -f1); [ "$g" = "$h" ] && echo "OK $l" || echo "DIFFERS $l"; done
grep -n '\[PENDING' ../PREREG-H3A.md                       # must print nothing: no open placeholder
$PY klists.py selftest --tmp "$SCR/st-k" && $PY seal.py selftest --tmp "$SCR/st-s" && $PY build_jobs.py selftest --tmp "$SCR/st-b"
cat OPSBENCH-RUN-COMMIT.txt
git -C /c/Users/raimo/world-model/_work/opsbench-h3a rev-parse HEAD                    # c009b9e0bf5629a77ecde807ad7368d51c0bda7a
git -C /c/Users/raimo/world-model/_work/opsbench-h3a status --porcelain --ignored      # must print nothing
git -C /c/Users/raimo/world-model/_work/opsbench-h3a -c core.autocrlf=false archive --format=tar HEAD | sha256sum   # cacdf2c1cff0d2b1333ec8c75fe737961936adf943f8fbaf6ced1b44eb0aa0f6
```
The case-study and `export-cache:` lines and the pre-freeze originals are not rechecked here: the case-study labels are not paths, and the cache files may have changed since the freeze (record 10.2.9).

**1b. Your commands on the closed paths (record 7.6.2).** While the closed folders are still empty, check that Claude Code refuses none of the commands the later steps need:
```
$PY seal.py counts D:/worldparts-data/census/sealed-h3a --jobs "$SCR/st-b/jobs.json" 2>/dev/null; echo "exit $?"     # counts with every job not finished, 'runner alive: no', exit 0
$PY klists.py scope-extract --out "$SCR/probe-scope.jsonl" D:/worldparts-data/census/h3a-scope/batch-00-pairing.jsonl 2>/dev/null; echo "exit $?"     # a nonzero exit from the script itself (no such file yet) is expected
```
(PowerShell)
```
New-Item -ItemType Directory -Force D:/worldparts-data/census/sealed-h3a/runner, D:/worldparts-data/census/h3a-scope/runner, D:/worldparts-data/census/sealed-h3a-manifests, D:/worldparts-data/census/h3a-work | Out-Null; "folders made"
```
A refusal by Claude Code (a permission denial, not the script's own exit) of any of these: stop and tell the owner before step 3. The owner then runs that kind of command in a separate window.

**1c. The launch method (steps 12, 16, 20, 23).** Test the hidden start with a harmless job, in scratch folders:
```
mkdir -p "$SCR/probe/runner" "$SCR/probe-work"
$PY -c "import json,sys; json.dump([dict(name='probe-sleep', cmd=['D:/worldparts-data/mutation/venv-branch/Scripts/python.exe', '-c', 'import time; time.sleep(1800)'])], open(sys.argv[1], 'w'))" "$SCR/probe/jobs.json"
cygpath -m "$SCR"
```
(PowerShell; write the `C:/…` form of `SCR` that `cygpath` printed in place of `<SCRW>`, in full: the here-string expands no variables)
```
$cmd = @'
$env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"
Set-Location $env:PYTHONPATH
& D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py <SCRW>/probe/jobs.json <SCRW>/probe/runner --workers 1 --active-workers 1 --work <SCRW>/probe-work *>> D:/worldparts-data/census/h3a-scope/runner/console-probe.txt
'@
$enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
Start-Process powershell.exe -ArgumentList '-NoProfile', '-NonInteractive', '-EncodedCommand', $enc -WindowStyle Hidden | Out-Null
"probe started"
```
Its console goes into the closed scope folder, so that this call names a closed path as steps 12 and 16 do. Never read that file.

Then, in a later tool call, about a minute later:
```
$PY seal.py counts "$SCR/probe" --jobs "$SCR/probe/jobs.json"     # other: 0 finished, 0 failed, 1 not finished; runner alive: yes
cat "$SCR/probe-work/POOL.json"                                    # the runner's pid and start time
```
1. Ask the owner to close this session and resume it in the same folder (`claude --continue`). Then run the counts again: `runner alive: yes`.
2. Stop the probe by that pid: (PowerShell) `Stop-Process -Id <pid>`. About three minutes later the counts must show `runner alive: no`, and the probe job's own process must be gone: its pid is in `$SCR/probe/runner/probe-sleep/attempts.jsonl` (a scratch file), and (PowerShell) `Get-Process -Id <that pid> -ErrorAction SilentlyContinue` must print nothing.
3. **If the probe survived the end of its tool call and the closed session, and the stop ended it,** the hidden start is the method of steps 12, 16, 20 and 23, and this session may be closed between daily checks. **Otherwise** the main method becomes the owner's own Windows PowerShell window, which no Claude session reads: the owner pastes the three lines inside the here-string. Tell the owner which, and log it.

**Stop and ask the owner** if any line of 1a differs, a placeholder is open, a self-test fails, or 1b or 1c fails.

### Step 2. Start the run log

Create `$H/H3A-RUNLOG.md`:
```
# H3a run log

Append-only. UTC. Digests, times, counts and failure classes only; never a job name or a result (PREREG-H3A 7.3, 7.4, 7.5).

- <UTC> Run operator started. Freeze commit <sha>. H3a hash <hash>, <N> manifest lines. Manifest lines match (paper, survey and opsbench items); no open placeholder; self-tests OK. Frozen worktree at c009b9e, clean, archive hash cacdf2c1…0aa0f6. Closed-path commands not refused. Launch method: <hidden start | owner's window>.
```
Commit (`H3a run log: start`) and push: `git push -u origin claude/h3a-run`.

### Step 3. Prepare the public entry (record 2.3, Appendix A)

```
git -C /c/Users/raimo/world-model/worldparts fetch origin
git -C /c/Users/raimo/world-model/worldparts worktree add -b claude/h3a-entry /c/Users/raimo/world-model/_work/h3a-entry origin/main
```
1. **Pick when the PR opens.** Not between 11:40 and 12:20 UTC, nor between 23:40 and 00:20 UTC (an opening near those boundaries can move T_R by 12 hours). Take a time about 10 minutes ahead and compute T_R and R:
   `$PY klists.py tr --pr-opened <that UTC time, e.g. 2026-10-19T22:00:00Z>` — it prints `t_r` and `round`.
   **Note the deadline D:** the start of the next forbidden window after that time (11:40 or 23:40 UTC). A PR that opens before D gets the same T_R.
2. **Append the entry** to the end of `benchmarks/operations/FREEZES.md`: the quoted block of the record's Appendix A, without the `> ` marks, with `<merge date, UTC>` the UTC date you expect the owner to merge (normally the day the PR opens), `N`, `<H3a hash>`, `<R>` and `<T_R>` (as `2026-10-20T12:00:00Z`) filled in. Change nothing else in the file.
3. **Commit** with the message `FREEZES: H3a locked before any reported census or gate run`. Do not push yet.
4. **Write the PR texts** into `$H/entry/`:
   - `pr-title.txt`: `H3a freeze: <H3a hash>, drand quicknet round <R> (<T_R> UTC)`;
   - `pr-body.txt`: the entry text, exactly as appended;
   - `branch.txt`: `claude/h3a-entry`;
   - `commits.txt`: `git -C /c/Users/raimo/world-model/_work/h3a-entry log --format=%B origin/main..HEAD`;
   - `diff.txt`: `git -C /c/Users/raimo/world-model/_work/h3a-entry diff origin/main...HEAD`.

### Step 4. The embargo scan (record 2.3.4)

```
$PY seal.py scan --mode embargo entry/pr-title.txt entry/pr-body.txt entry/branch.txt entry/commits.txt entry/diff.txt
```
It must end with `0 hits` (exit 0). Any hit: fix the text, scan again, and tell the owner what kind of hit it was (the scan prints file, line and category only). Log the result.

### Step 5. Open the PR, with the owner's OK

1. **Ask the owner:** "Ready to push `claude/h3a-entry` to raimondasl/worldparts and open the PR titled `<title>`, T_R `<T_R>`, round `<R>`. This OK holds until `<D>` UTC; after that I recompute T_R and ask again. OK?" Wait for a clear yes.
2. **Right before the push,** check T_R again: `$PY klists.py tr --pr-opened $(date -u -d '+2 min' +%Y-%m-%dT%H:%M:%SZ)`. It must give the `t_r` and `round` of `pr-title.txt`, and the time must be before D.
   - **If not, push nothing.** Fix the entry with a new commit on the unpushed branch (no amend or reset: rule 13), then redo step 3.4, the scan of step 4 and the owner's OK. Both T_R are named before either round is published, and only the title's and the merged entry's count (record 4.3.1).
3. Push and open:
   ```
   git -C /c/Users/raimo/world-model/_work/h3a-entry push -u origin claude/h3a-entry
   gh pr create --repo raimondasl/worldparts --base main --head claude/h3a-entry --title "$(cat entry/pr-title.txt)" --body-file entry/pr-body.txt
   gh pr view claude/h3a-entry --repo raimondasl/worldparts --json number,url,createdAt,headRefOid
   ```
4. **Check T_R against the real opening time:** `$PY klists.py tr --pr-opened <createdAt>` must give the same `t_r` and `round` as the title. If not, **stop and tell the owner; change nothing yourself, and make no capture (step 6) until the owner decides.**
5. Log the PR number, URL, `createdAt`, head commit and both checks.

### Step 6. The web-archive captures, right after the PR opens, each checked at once (record 2.4, 4.3.3)

1. **Capture** both URLs with Save Page Now (anonymous GET, no login, no extra headers):
   ```
   curl -s -o /dev/null -D - "https://web.archive.org/save/https://github.com/raimondasl/worldparts/pull/<number>"
   curl -s -o /dev/null -D - "https://web.archive.org/save/https://raw.githubusercontent.com/raimondasl/worldparts/<headRefOid>/benchmarks/operations/FREEZES.md"
   ```
   Read each capture's 14-digit time-stamp from the `location` or `content-location` header (`/web/<stamp>/<url>`). If there is none, wait a few minutes and look it up:
   `curl -s "https://web.archive.org/cdx/search/cdx?url=<the captured URL>&output=json"`.
2. **Fetch and check each capture at once:**
   ```
   curl -sSfL --compressed -o entry/capture-<stamp>.txt -w '%{http_code} %{url_effective}\n' "https://web.archive.org/web/<stamp>id_/<captured URL>"
   $PY klists.py check-public --round <R> --capture <stamp> --archived entry/capture-<stamp>.txt --h3a-hash <H3a hash>
   ```
   - The fetch must print `200` and a final URL with `/web/<stamp>id_/`. If the archive redirected to another stamp, use that stamp (and name the file by it).
   - **A curl error, a code other than 200, or a saved file that is a Wayback or GitHub error, login or rate-limit page is a failed fetch,** not a failed capture: wait a few minutes and fetch again.
   - Log every capture's URL, stamp and `check-public` result, not only the first OK.
3. **If neither capture is accepted** (both fetched, neither shows the hash and R), capture again, still well before T_R, check again, and tell the owner.
4. Tell the owner the captures are made and checked.

### Step 7. After the owner merges

`gh pr view <number> --repo raimondasl/worldparts --json mergedAt,mergeCommit` — log them. Then capture `https://raw.githubusercontent.com/raimondasl/worldparts/main/benchmarks/operations/FREEZES.md` as in step 6.1, and log its stamp. If the merge's UTC date differs from the date in the entry's heading, tell the owner; change nothing.

### Step 8. Wait for T_R

Nothing of H3a runs before T_R. (The AV-min calibration of the night before is a development run of the owner's, not yours.)

### Step 9. After T_R: was the entry public before R? (record 4.3.3–4.3.4)

For each capture of step 6 with a stamp before T_R, run the check again on its saved content:
```
$PY klists.py check-public --round <R> --capture <stamp> --archived entry/capture-<stamp>.txt --h3a-hash <H3a hash>
```
One `OK, public before the round` is enough. Log each result.

**If none is accepted, R is void.** Then query the CDX API for both URLs of step 6 (after T_R), save the outputs to `entry/cdx-*.json`, log them, derive nothing, and tell the owner. A new T_R is set by a new dated entry, which is the owner's call. R is void only when no capture dated before T_R shows both the hash and R; a failed fetch never voids it (fetch it again).

### Step 10. Save the beacon from two endpoints (record 4.1, 4.4)

1. **The chain info, at both endpoints, every field of record 4.1:**
   ```
   for u in https://api.drand.sh https://drand.cloudflare.com; do curl -sSf "$u/$CH/info" | $PY -c "import json,sys; d=json.load(sys.stdin); want=dict(hash='$CH', period=3, genesis_time=1692803367, schemeID='bls-unchained-g1-rfc9380', groupHash='f477d5c89f21a17c863a7f937c6a6d15859414d2be09cd448d4279af331c5d3e'); got={k: d.get(k) for k in want}; b=d.get('beaconID') or (d.get('metadata') or {}).get('beaconID'); print(sys.argv[1], 'OK' if got == want and b == 'quicknet' else ('DIFFERS', got, b))" "$u"; done
   ```
   Both must print `OK`. A `DIFFERS`: stop and tell the owner. A failed fetch: try again, or use `api2.drand.sh` or `api3.drand.sh`.
2. **The beacon, into temporary names first:**
   ```
   curl -sSf -o "$SCR/beacon-api.tmp" https://api.drand.sh/$CH/public/<R>; echo "exit $?"; date -u +%Y-%m-%dT%H:%M:%SZ
   curl -sSf -o "$SCR/beacon-cf.tmp" https://drand.cloudflare.com/$CH/public/<R>; echo "exit $?"; date -u +%Y-%m-%dT%H:%M:%SZ
   for f in "$SCR"/beacon-*.tmp; do $PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(sys.argv[1], 'round OK' if d.get('round') == int(sys.argv[2]) else 'WRONG ROUND')" "$f" <R>; done
   ```
   Keep a file only if its curl exited 0 and it prints `round OK`: `mv "$SCR/beacon-api.tmp" H3A-BEACON-R<R>-api.json` and `mv "$SCR/beacon-cf.tmp" H3A-BEACON-R<R>-cf.json` (`mv` keeps the bytes unchanged). Otherwise fetch again a minute later; an endpoint that keeps failing is replaced by `api2.drand.sh` or `api3.drand.sh` (file `-api2` or `-api3`). Nothing that was not kept is ever logged as a beacon.
3. Never edit a kept file. Log both kept files' URLs and fetch times.

### Step 11. Derive and verify the k lists; commit them before any job (record 4.5–4.6)

With the two file names, URLs and fetch times that step 10 kept (shown here for `-api` and `-cf`):
```
$PY klists.py derive --round <R> --beacon H3A-BEACON-R<R>-api.json --beacon-url https://api.drand.sh/$CH/public/<R> --beacon-fetched <UTC 1> --beacon H3A-BEACON-R<R>-cf.json --beacon-url https://drand.cloudflare.com/$CH/public/<R> --beacon-fetched <UTC 2> --out KLISTS-H3A.json
$PY klists.py verify --klists KLISTS-H3A.json --beacon H3A-BEACON-R<R>-api.json --beacon H3A-BEACON-R<R>-cf.json
sha256sum KLISTS-H3A.json H3A-BEACON-R<R>-*.json
```
`verify` must print `OK, byte-identical to the frozen derivation`. A refusal of `derive` stops everything: log it as a deviation and tell the owner. Commit the beacons, `KLISTS-H3A.json`, the `entry/` files and the run log (with the SHA-256 of each file); push.

### Step 12. The scope pass (record 6.5.3; not sealed, but closed)

```
$PY build_jobs.py scope --klists KLISTS-H3A.json --batch 0 --out SCOPE-JOBS-00.json
sha256sum SCOPE-JOBS-00.json
```
Log its SHA-256, commit and push it. Then start it as in step 16 (its checks included, with `SCOPE-JOBS-00.json` and `KLISTS-H3A.json`), with this command (PowerShell):
```
$cmd = @'
$env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"
Set-Location $env:PYTHONPATH
& D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a/SCOPE-JOBS-00.json D:/worldparts-data/census/h3a-scope/runner --workers 3 --active-workers 1 --work D:/worldparts-data/census/h3a-work *>> D:/worldparts-data/census/h3a-scope/runner/console.txt
'@
New-Item -ItemType Directory -Force D:/worldparts-data/census/h3a-scope/runner, D:/worldparts-data/census/h3a-work | Out-Null
$enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
Start-Process powershell.exe -ArgumentList '-NoProfile', '-NonInteractive', '-EncodedCommand', $enc -WindowStyle Hidden | Out-Null
"scope runner started"
```
1. **About a minute later:**
   ```
   $PY seal.py counts D:/worldparts-data/census/h3a-scope --jobs SCOPE-JOBS-00.json 2>/dev/null
   cat "$W/POOL.json"
   ```
   The counts must show `runner alive: yes` or `other: 1 finished`, and `POOL.json` a new pid and start time; log them. If neither: tell the owner (the fallback of step 16.4).
2. It takes minutes. Check now and then (no `tail -f`) until the counts show `other: 1 finished, 0 failed, 0 not finished` and `runner alive: no`.
3. **A failure:** retry once (step 19.1, with `h3a-scope` and `SCOPE-JOBS-00.json`). If it fails again: `$PY seal.py classify D:/worldparts-data/census/h3a-scope --jobs SCOPE-JOBS-00.json 2>/dev/null`, log the class and stop: there is no subsample without the scope. Tell the owner.

### Step 13. Scope extract and the subsample (record 6.5.3–6.5.4)

```
$PY klists.py scope-extract --out SCOPE-H3A.jsonl D:/worldparts-data/census/h3a-scope/batch-00-pairing.jsonl
$PY klists.py subsample --klists KLISTS-H3A.json --scope SCOPE-H3A.jsonl --out SUBSAMPLE-H3A.json
```
- Exit 0: it prints the 23 k, the full-gate k and the file's SHA-256. These are list files; you may read them.
- **Exit 2** (fewer than 23 supported k): it names the next batch. Rename `SCOPE-H3A.jsonl` to `SCOPE-H3A-b00.jsonl` (keep it; it is committed too). Build, commit and run `--batch 1` as in step 12 (`SCOPE-JOBS-01.json`, same runner folder; in the command, `SCOPE-JOBS-01.json` in place of `-00`). Then extract again from both pairing files into `SCOPE-H3A.jsonl` and run `subsample` again.
- Any other refusal (a record with no status or an unknown status): stop and tell the owner.

### Step 14. Build the sealed jobs (record 9.3)

```
$PY build_jobs.py sealed --klists KLISTS-H3A.json --beacon H3A-BEACON-R<R>-api.json --beacon H3A-BEACON-R<R>-cf.json --scope SCOPE-H3A.jsonl --subsample SUBSAMPLE-H3A.json --out JOBS-H3A.json --full-out JOBS-H3A-FULL.json --plan PLAN-H3A.json
```
It re-derives the k lists and the subsample and refuses any byte that differs. It prints the job counts, the three SHA-256 and the CPU table for the actual plant types. Expected: 162 sealed jobs (114 census X chunk jobs, the 2 `x-…-sub` jobs, 46 screens), or 160 if the X sample holds every subsample k; and 10 full-gate jobs. Log the counts, the SHA-256 and the table's block totals.

### Step 15. Commit and push the list files, before the runner starts (record 9.3.6)

Commit `SCOPE-H3A.jsonl` (and `SCOPE-H3A-b00.jsonl`), `SUBSAMPLE-H3A.json`, `JOBS-H3A.json`, `JOBS-H3A-FULL.json`, `PLAN-H3A.json`, and the run log with `sha256sum` of each. Push `claude/h3a-run`. Log the commit id.

### Step 16. Start the sealed runner (record 9.4, Appendix B)

1. **Ask the owner** whether an H3b critical-path development run (AV-min calibration, the M8 pilot, the baselines) is running now. If yes, create the PAUSE file first (step 18); the runner then waits.
2. **Check the files the runner will read** (before every start and restart):
   ```
   git -C /c/Users/raimo/world-model/_work/h3a-run status --porcelain -- opsbench/paper/h3a    # must print nothing: every list file and the run log committed
   sha256sum JOBS-H3A.json KLISTS-H3A.json SUBSAMPLE-H3A.json                               # each equal to its value in the run log
   cat "$W/POOL.json" 2>/dev/null                                                           # the last holder's pid and start time (none before the first start)
   ```
   Log both checks. Any difference: stop and tell the owner.
3. **Start it** (PowerShell). This is Appendix B's command, run in a hidden Windows PowerShell process so that nothing of its output reaches any session (or, if step 1c chose it, pasted by the owner into their own window):
   ```
   $cmd = @'
   $env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"
   Set-Location $env:PYTHONPATH
   & D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a/JOBS-H3A.json D:/worldparts-data/census/sealed-h3a/runner --workers 3 --active-workers 1 --work D:/worldparts-data/census/h3a-work *>> D:/worldparts-data/census/sealed-h3a/runner/console.txt
   '@
   New-Item -ItemType Directory -Force D:/worldparts-data/census/sealed-h3a/runner, D:/worldparts-data/census/h3a-work, D:/worldparts-data/census/sealed-h3a-manifests | Out-Null
   $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
   Start-Process powershell.exe -ArgumentList '-NoProfile', '-NonInteractive', '-EncodedCommand', $enc -WindowStyle Hidden | Out-Null
   "sealed runner started"
   ```
   (In the here-string, the closing `'@` must stand at the start of its line.)
4. **About a minute later:**
   ```
   $PY seal.py counts D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json 2>/dev/null
   cat "$W/POOL.json"
   ```
   The counts must show `runner alive: yes` (it is `yes` while the runner runs, paused or not), and `POOL.json` must show a pid and a `started` time that differ from those of 16.2. **That pid is the runner's;** log it with the start time. If the runner is not alive, or `POOL.json` did not change (the new runner did not start, for example because another held the pool lock), do not start it again blindly: tell the owner. The fallback is that the owner opens a new Windows PowerShell window, which no Claude session reads, and pastes the three command lines inside the here-string.
5. Tell the owner: started, alive, the pid, the counts.

**Pacing (O9).** `--active-workers 1 --workers 3`: one job while the owner uses the PC (input in the last 600 s), three once they are away. More than 3 (at most 6) only with the owner's OK; it needs a restart with a new `--workers` (step 20). `D:/worldparts-data/census/h3a-work/WORKERS` can only lower the limit.

### Step 17. Once a day while the runs go on (record 7.3.1, 7.5, 9.6.4)

1. **The counts:**
   ```
   $PY seal.py counts D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json 2>/dev/null; echo "exit $?"
   test -e "$W/PAUSE" && echo "PAUSE file present: yes" || echo "PAUSE file present: no"
   ```
   `runner alive: no` with jobs not finished means the runner has stopped, PAUSE or not: restart it (step 20). A PAUSE file that nobody asked for (the owner's pause forgotten): ask the owner.
2. **The manifest, with the runner paused** (record 7.5.3). (PowerShell)
   ```
   if (Test-Path D:/worldparts-data/census/h3a-work/PAUSE) { "the owner's pause is in force: leave it" } else { New-Item -ItemType File D:/worldparts-data/census/h3a-work/PAUSE | Out-Null; "PAUSE created by the run operator"; Start-Sleep -Seconds 15 }
   ```
   Then:
   ```
   M=MANIFEST-H3A-$(date -u +%Y%m%dT%H%M%SZ).sha256; echo "$M"
   $PY seal.py manifest D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json --out "D:/worldparts-data/census/sealed-h3a-manifests/$M" 2>/dev/null; echo "exit $?"
   ```
   Then, only if you created the PAUSE file: (PowerShell) `Remove-Item D:/worldparts-data/census/h3a-work/PAUSE`. Never remove a PAUSE the owner asked for; if the owner asks for a pause while yours is in place, it becomes theirs (log it).
   - `manifest` prints only its SHA-256, the UTC time and the not-finished counts per block.
   - A nonzero exit: log "manifest failed, retried" (no text), and make it again with a new `M` (nothing is written when it fails). After three failures, remove your PAUSE and tell the owner.
3. **Log** the counts, `runner alive`, `PAUSE file present`, the manifest's file name `M`, its SHA-256 and UTC time, and the not-finished counts. Commit and push. Report the same to the owner (section 2).
4. **Checkpoint, Fri Oct 23 00:00 UTC:** if fewer than half of the census X jobs, or fewer than half of the screen jobs, have finished, ask the owner: more away workers, or accept the spill.
5. If the owner asks at the H3b freeze, give the latest manifest's SHA-256, time and not-finished counts (record 7.5.5).

### Step 18. Pause and resume (record 9.4.2–9.4.3) (PowerShell)

When the owner says an H3b critical-path development run starts:
`New-Item -ItemType File -Force D:/worldparts-data/census/h3a-work/PAUSE`
When the owner says it has ended:
`Remove-Item D:/worldparts-data/census/h3a-work/PAUSE`
PAUSE stops new work and freezes the running jobs; the runner stays alive. Log each pause and resume, and whose it is.

### Step 19. Failed jobs (record 7.4)

1. **A failed job is retried once, with nothing read.** When `counts` shows failed jobs and the runner has ended (`runner alive: no`, nothing not finished), start the runner again as in step 16 (its checks and the pid included) with `--retry-failed` added after `--work D:/worldparts-data/census/h3a-work`. Log the retry with the failed counts per block.
2. **If a job fails again:** `$PY seal.py classify D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json 2>/dev/null`. It prints each failed job's block and one class (refusal, memory, environment/IO, code error, unknown), never a name or text. Log the date, the block and the class; tell the owner. Nobody reads `stderr.txt`. A runner fix is a dated amendment, the owner's.
3. **If failures pile up while the runner runs** (three or more in a block), tell the owner at once; the owner decides whether to pause.

### Step 20. Restarts (record 9.5)

The runner resumes on its own when started again: a job without `DONE.json` runs again (census X keeps its complete draws; the gate resumes from its checkpoint). If `counts` shows `runner alive: no` with jobs not finished, PAUSE file or not, the runner has stopped: start it again exactly as in step 16, its checks and the new pid included (the console is appended to; a restarted runner obeys PAUSE). The same after a PC restart. For a planned PC restart, wait for a pause between blocks if one comes within a day. To stop the runner on the owner's word: (PowerShell) `Stop-Process -Id <the pid logged at its start>`; its jobs end with it. Log every stop and restart.

### Step 21. The final manifest (record 7.5.3)

When `counts` shows nothing not finished in census X and screen (failed jobs retried and classified), the runner has ended, so no pause is needed:
```
M=MANIFEST-H3A-$(date -u +%Y%m%dT%H%M%SZ).sha256; echo "$M"
$PY seal.py manifest D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json --out "D:/worldparts-data/census/sealed-h3a-manifests/$M" --final 2>/dev/null; echo "exit $?"
```
Log its file name, SHA-256 and time; commit; push; tell the owner. `--final` refuses while a job is unfinished.

### Step 22. Before the H3b freeze: the transcript scan (record 7.6.3)

When the owner gives you the transcript files (`.jsonl`) of every H3b agent and every development session from T_R to the freeze (never this session's own):
```
$PY seal.py scan --mode sealed <the transcript files>
```
Do not open the transcripts yourself; the scan reads them and prints file, line, kind and category, never text. Give the owner the number of hits per category (expected: none) and the file and line of each hit, and log the counts.

### Step 23. After H3b is public and captured: unsealing (record 7.7), only on the owner's word

It needs step 21's final manifest. If the owner asks to unseal while jobs are not finished, ask how to proceed.

1. **Verify, before anything is opened.** Build the list of manifests from the run log (every file name `M` of steps 17 and 21, in time order, each as `D:/worldparts-data/census/sealed-h3a-manifests/<M>`):
   ```
   $PY seal.py chain --jobs JOBS-H3A.json --sealed D:/worldparts-data/census/sealed-h3a <every manifest, in time order> --names 2>/dev/null; echo "exit $?"
   $PY seal.py verify D:/worldparts-data/census/sealed-h3a <the final manifest> --names 2>/dev/null; echo "exit $?"
   $PY -c "import hashlib,sys; [print(hashlib.sha256(open(p,'rb').read()).hexdigest(), p) for p in sys.argv[1:]]" <the same manifests>
   ```
   Each manifest's SHA-256 must equal its value in the run log. Report any difference to the owner before anything is opened. A `DIFFERS` whose paths are only `runner/*.tmp` files (the runner's state or pool file caught mid-replace) is reported as such, and the owner rules on it (record 7.7.2).
2. **Then** the owner lifts the six deny rules (record 7.7.3). After that, copy the manifests into `$H/manifests/`, commit and push.
3. **The full gate** (`JOBS-H3A-FULL.json`) starts after that, once the sealed runner has ended (otherwise ask the owner). First the checks of step 16.2, with `JOBS-H3A-FULL.json` added to the `sha256sum` line. Then (PowerShell):
   ```
   $cmd = @'
   $env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"
   Set-Location $env:PYTHONPATH
   & D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a/JOBS-H3A-FULL.json D:/worldparts-data/census/h3a-full/runner --workers 3 --active-workers 1 --work D:/worldparts-data/census/h3a-work *>> D:/worldparts-data/census/h3a-full/runner/console.txt
   '@
   New-Item -ItemType Directory -Force D:/worldparts-data/census/h3a-full/runner, D:/worldparts-data/census/h3a-work | Out-Null
   $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
   Start-Process powershell.exe -ArgumentList '-NoProfile', '-NonInteractive', '-EncodedCommand', $enc -WindowStyle Hidden | Out-Null
   "full-gate runner started"
   ```
   Check it as in step 16.4, with `$PY seal.py counts D:/worldparts-data/census/h3a-full --jobs JOBS-H3A-FULL.json --after-h3b 2>/dev/null`. It yields first to the stage-1 bar items (record 9.6.2): pause it when the owner says so (step 18). After unsealing, the owner decides who reads what; report counts only until then.
4. **Replacements (record 6.5.8, O21).** The census X and screens of replacement k run only from a new jobs file fixed by a dated amendment of the owner's (in H3b), committed and pushed before it runs. Run it as that amendment says, and report its counts as post-H3b runs.

---

## 5. Stop and ask the owner when

- a check of step 1 fails, a `[PENDING` placeholder is still open in the record, a command of step 1b is refused, or the launch test of step 1c fails;
- the embargo scan has a hit you cannot fix in the text, or T_R does not match the time right before the push or the PR's real opening time;
- no capture is accepted by `check-public` (before T_R: capture again; after T_R: R is void);
- the chain info differs, the two beacons disagree, or `derive`, `verify`, `subsample` or `build_jobs.py sealed` refuses;
- the runner is not alive after a start, `POOL.json` did not change, failures pile up, or a manifest fails three times;
- anyone asks you to read a closed file, to name a job's state, or to take part in H3b;
- the owner asks to unseal while jobs are not finished;
- the record and this brief seem to differ.
