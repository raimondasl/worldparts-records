"""Write locators.json: the exact letter case of every path and twin_of name that the given certificates hold.

This is a maintenance tool. It was run on the disk where the certificates were written, to record the letter case
that the certificates lost. Readers do not need to run it: ``verify_certs.py`` reads ``locators.json``.

    python -B -I checker/build_locators.py --data-root <data root> --certs <list file> --out checker/locators.json

``--certs`` is a text file with one certificate path per line (relative to the data root, with or without a leading
``data/``, or absolute). The tool fills two tables:

* ``locators``: for each absolute path field of each certificate, it applies the prefix rules of ``pathmap.RULES``.
  It then walks the remainder one name at a time. It takes the exact name where it exists and otherwise the one
  entry that differs only in case.
* ``twin_of``: for each certificate with a ``twin_of`` name, the file in the certificate's own folder with exactly
  that name, or otherwise the one file whose name differs only in case. The key is the certificate's SHA-256, so
  the entry holds for a copy of the certificate in any folder.

If there are two such entries, or none, it records the path or name as unresolved and exits with status 1.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pathmap  # noqa: E402

FIELDS = (("w_star", "locator", "path"), ("w_star", "bundle_dir"), ("w_star", "source_root"),
          ("imported_from", "file"), ("trade_of", "file"))
USED_BY_VERIFY = {"w_star.locator.path", "w_star.bundle_dir", "w_star.source_root"}


def get(d, keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d if isinstance(d, str) else None


def case_insensitive(root, rel):
    """(exact-case relative path, None) or (None, reason)."""
    cur, out = root, []
    for name in [p for p in rel.split("/") if p]:
        try:
            entries = os.listdir(cur)
        except OSError as e:
            return None, f"cannot list {cur}: {e}"
        if name in entries:
            hit = name
        else:
            near = [e for e in entries if e.lower() == name.lower()]
            if len(near) != 1:
                return None, f"{len(near)} entries match {name!r} in {cur} ignoring case"
            hit = near[0]
        out.append(hit)
        cur = os.path.join(cur, hit)
    return "/".join(out), None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--certs", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    with open(a.certs, encoding="utf-8") as fh:
        certs = [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]
    table, unresolved = {}, {}
    names, names_unresolved = {}, {}
    fields_of = collections.defaultdict(set)
    for c in certs:
        rel_c = c[5:] if c.startswith("data/") else c
        p = rel_c if os.path.isabs(rel_c) else os.path.join(a.data_root, rel_c)
        with open(p, "rb") as fh:
            raw = fh.read()
        cert = json.loads(raw.decode("utf-8"))
        for keys in FIELDS:
            v = get(cert, keys)
            if v is None or not any(v.replace("\\", "/").startswith(r[0]) for r in pathmap.RULES):
                continue  # absent, or not an absolute path (a few link fields hold a search label)
            fields_of[v].add(".".join(keys))
            if v in table or v in unresolved:
                continue
            rel = pathmap.rule_relative(v)
            exact, why = case_insensitive(a.data_root, rel)
            if exact is None:
                unresolved[v] = why
            else:
                table[v] = exact
        tw = cert.get("twin_of")
        if isinstance(tw, str) and tw:
            sha = hashlib.sha256(raw).hexdigest()
            release = "data/" + os.path.relpath(p, a.data_root).replace("\\", "/")
            folder = os.path.dirname(p)
            exact, why = case_insensitive(folder, tw)
            if exact is None:
                names_unresolved[sha] = dict(certificate=release, recorded=tw, reason=why)
            else:
                names[sha] = dict(certificate=release, recorded=tw, on_disk=exact)
    used = {v for v, fs in fields_of.items() if fs & USED_BY_VERIFY}
    differ = {v for v, rel in table.items() if rel != pathmap.rule_relative(v)}
    counts = dict(certificates=len(certs), distinct_paths=len(fields_of), resolved=len(table),
                  unresolved=len(unresolved), case_differs=len(differ),
                  distinct_paths_read_by_verify=len(used), case_differs_read_by_verify=len(differ & used),
                  by_field={f: dict(distinct=len([v for v, fs in fields_of.items() if f in fs]),
                                    case_differs=len([v for v in differ if f in fields_of[v]]))
                            for f in sorted({f for fs in fields_of.values() for f in fs})},
                  twin_of=dict(certificates=len(names) + len(names_unresolved), resolved=len(names),
                               unresolved=len(names_unresolved),
                               case_differs=len([e for e in names.values() if e["on_disk"] != e["recorded"]])))
    doc = dict(schema=pathmap.SCHEMA,
               about="'locators': each key is a path exactly as certificates hold it; each value is the same file or "
                     "folder, relative to the data root, with the letter case it has on disk. 'twin_of': each key is "
                     "the SHA-256 of a certificate; 'recorded' is its twin_of name and 'on_disk' the name of that file "
                     "in the certificate's folder. verify_certs.py requires each value to exist with exactly this "
                     "case.",
               rules=[list(r) for r in pathmap.RULES], counts=counts,
               locators=dict(sorted(table.items())), unresolved=dict(sorted(unresolved.items())),
               twin_of=dict(sorted(names.items())), twin_of_unresolved=dict(sorted(names_unresolved.items())))
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps(counts, indent=1))
    return 1 if unresolved or names_unresolved else 0


if __name__ == "__main__":
    sys.exit(main())
