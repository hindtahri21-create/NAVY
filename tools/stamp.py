"""Give every file of the page the same version, so a browser never mixes old and new files.
Run it before every commit:  python3 tools/stamp.py"""
import re, glob, hashlib, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs'); os.chdir(D)
JS = [f for f in glob.glob('**/*.js', recursive=True)] + ['index.html']
bare = lambda s: re.sub(r'\?v=[0-9a-f]{8}', '', s); T = {f: bare(open(f, encoding='utf-8').read()) for f in JS}; h = hashlib.sha1()
for f in sorted(glob.glob('**/*', recursive=True)):
    if os.path.isfile(f) and not f.startswith('_'): h.update(f.encode()); h.update(T[f].encode() if f in T else open(f, 'rb').read())
v = '?v=' + h.hexdigest()[:8]
for f, s in T.items():
    s = re.sub(r'''((?:^|[;}\s])(?:import|export)\b[^;'"`]*?from\s*|^import\s*|import\()(['"])(\.\.?/[^'"]+?\.js)\2''', lambda m: f'{m[1]}{m[2]}{m[3]}{v}{m[2]}', s, flags=re.M) if f.endswith('.js') else re.sub(r'((?:src|href)=")((?:config|engine|app)\.(?:js|css))"', rf'\1\2{v}"', s)
    open(f, 'w', encoding='utf-8').write(s)
print(v)
