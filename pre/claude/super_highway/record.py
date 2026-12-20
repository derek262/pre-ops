import sys, json
e = json.load(open('data/email_docs.json'))
for line in sys.stdin.read().strip().splitlines():
    to, kind, fid = line.split('|')
    hit = [x for x in e.get(to, []) if x['kind'] == kind]
    if not hit: print('NO ENTRY', to, kind); continue
    hit[0]['drive'] = f'https://drive.google.com/file/d/{fid}/view'
json.dump(e, open('data/email_docs.json', 'w'), indent=1)
print(sum(1 for v in e.values() for x in v if x.get('drive')), 'of', sum(len(v) for v in e.values()), 'in Drive')
