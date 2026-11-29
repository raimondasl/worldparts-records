import sys, pathlib
p = pathlib.Path("D:/worldparts-data/survey-e5a/s1/stage2-decisions.txt")
lines = p.read_text(encoding="utf-8").splitlines()
# usage: edit.py G field=value ...   fields: id,name,dec,code,i1,i2,i3,i4,i5,date,notes
F = {"id":1,"name":2,"dec":3,"code":4,"i1":5,"i2":6,"i3":7,"i4":8,"i5":9,"date":10,"notes":11}
g = sys.argv[1]
for i, l in enumerate(lines):
    parts = l.split("|")
    if parts[0] == g:
        while len(parts) < 12: parts.append("")
        for kv in sys.argv[2:]:
            k, v = kv.split("=", 1)
            parts[F[k]] = v
        lines[i] = "|".join(parts)
        break
else:
    sys.exit("not found " + g)
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
