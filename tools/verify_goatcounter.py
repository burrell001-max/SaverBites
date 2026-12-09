import glob, os, re, sys

SNIPPET = ('<script data-goatcounter="https://saverbites.goatcounter.com/count"\n'
           '        async src="//gc.zgo.at/count.js"></script>')

files = [f for f in glob.glob('**/*.html', recursive=True)
         if 'node_modules' not in f.split(os.sep) and 'tests' not in f.split(os.sep)]
bad = []
for f in files:
    s = open(f, encoding='utf-8', newline='').read()
    n = s.count('data-goatcounter')
    h = s.lower().rfind('</head>')
    i = s.find('data-goatcounter')
    if n != 1:
        bad.append((f, 'tags=%d' % n)); continue
    if i > h:
        bad.append((f, 'after head')); continue
    if SNIPPET not in s:
        bad.append((f, 'snippet text differs')); continue
    if 'yesno.goatcounter' in s:
        bad.append((f, 'old account still present')); continue
print('files:', len(files), '| problems:', len(bad))
for b in bad[:10]:
    print(b)
