import hashlib, json, os, sys

listing = sys.argv[1]
where = {}
for line in open("RELEASE-MANIFEST.sha256", encoding="utf-8"):
    digest, path = line.rstrip("\n").split(" *", 1)
    if os.path.isfile(path):
        where.setdefault(digest, path)
lines = open(listing, encoding="utf-8").read().splitlines()
want = lines[0].split()[3]
version = lines[1].split()[3].rstrip(";")
libs = json.loads(lines[1].split("libraries ", 1)[1])
h = hashlib.sha256(version.encode() + json.dumps(libs, sort_keys=True).encode())
for line in lines[3:]:
    digest, path = line.split("  ", 1)
    data = open(where[digest], "rb").read().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == digest, path
    h.update(path.encode() + b"\0" + data)
print("OK" if h.hexdigest() == want else "FAILED", want)
