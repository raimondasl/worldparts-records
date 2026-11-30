"""S2s: look inside a public GitHub repository without the API (stage-2 evidence lookups).

Usage:
  python s2s_gh_peek.py ls   owner/repo [path]        list a directory at HEAD (github.com tree page)
  python s2s_gh_peek.py cat  owner/repo path [n]      print the first n lines (default 120) of a file at HEAD (raw)
  python s2s_gh_peek.py grep owner/repo path regex    print matching lines with line numbers
Default urllib User-Agent, no credentials, at least 3 s between calls; each call logged to fetch-log.tsv.
"""
import re, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else __file__.rsplit("/", 1)[0])
import s2s_stage2_fetch as f  # noqa: E402


def main():
    time.sleep(3)  # keep a 3 s gap even when another fetch process is running
    cmd, repo = sys.argv[1], sys.argv[2]
    path = sys.argv[3] if len(sys.argv) > 3 else ""
    if cmd == "ls":
        url = f"https://github.com/{repo}/tree/HEAD/{path}" if path else f"https://github.com/{repo}"
        st, body = f.get(url)
        s = body.decode("utf-8", "replace")
        items = sorted(set(re.findall(r'"name":"([^"]{1,160})","path":"([^"]*)","contentType":"(file|directory)"', s)))
        print(url, st)
        for n, p, t in items:
            print(("D " if t == "directory" else "F ") + p)
    else:
        url = f"https://raw.githubusercontent.com/{repo}/HEAD/{path}"
        st, body = f.get(url)
        print(url, st)
        lines = body.decode("utf-8", "replace").splitlines()
        if cmd == "cat":
            n = int(sys.argv[4]) if len(sys.argv) > 4 else 120
            for i, l in enumerate(lines[:n], 1):
                print(f"{i:5d}: {l[:220]}")
        elif cmd == "grep":
            rx = re.compile(sys.argv[4], re.I)
            for i, l in enumerate(lines, 1):
                if rx.search(l):
                    print(f"{i:5d}: {l[:220]}")


if __name__ == "__main__":
    main()
