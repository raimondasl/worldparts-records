"""S2s: build the stage-2 starting view (records, abstracts, links, README heads) for the stage-2 groups.

The stage-2 groups are every group S1s passed at stage 1 (include or unsure) plus every check group
that S2s passed and S1s excluded (ADDENDUM section 6). Input: a JSON list of group ids.
Output: D:/worldparts-data/survey-e5a-supplement/screening-S2s/stage2-view.txt
Run from the repository root with CPython 3.12: python s2s_stage2_view.py <groups.json>
"""
import json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import s2s_stage1_view as v  # noqa: E402

URL_RE = re.compile(r"https?://[^\s)\]}>\"',]+")


def main():
    ids = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    tmp = v.OUT / "_stage2-ids.json"
    tmp.write_text(json.dumps({"check": ids}), encoding="utf-8")
    sys.argv = [sys.argv[0], str(tmp)]
    v.main()
    src = v.OUT / "stage1-check-view.txt"
    dst = v.OUT / "stage2-view.txt"
    src.replace(dst)
    tmp.unlink()
    # also list every URL that appears in each group's text, for the evidence fetch
    groups, cur = {}, None
    for line in dst.read_text(encoding="utf-8").splitlines():
        m = re.match(r"=== \[\d+\] GROUP (E\d+)", line)
        if m:
            cur = m.group(1)
            groups[cur] = []
            continue
        if cur and not line.startswith("   | "):
            groups[cur].extend(u.rstrip(".;") for u in URL_RE.findall(line))
    (v.OUT / "stage2-urls.json").write_text(json.dumps({g: sorted(set(u)) for g, u in groups.items()}, indent=1),
                                            encoding="utf-8")
    print("groups:", len(groups))


if __name__ == "__main__":
    main()
