import re, sys, glob
pat = re.compile(r'Event\s+(EV_\w+)\s*\(\s*"([^"]*)"\s*,\s*([^,]+),\s*("[^"]*"|NULL)\s*,\s*("[^"]*"|NULL)\s*,\s*((?:"[^"]*"\s*)+)', re.S)
for f in sys.argv[1:]:
    for path in glob.glob(f):
        s = open(path, encoding='latin1').read()
        for m in pat.finditer(s):
            doc = re.sub(r'"\s*"', '', m.group(6)).strip('"\n ')
            print(f"{path.split('/')[-1]:22s} {m.group(2):24s} {m.group(4):10s} {m.group(5):40s} {doc[:90]}")
