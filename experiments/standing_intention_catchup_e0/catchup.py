#!/usr/bin/env python3
"""Standing-intention catch-up: local, deterministic, advisory; no network or writes to GitHub."""
import argparse, hashlib, json, re
from collections import Counter
from pathlib import Path

REPO = 'humanaios-ui/operations'
SCHEMA = 'humanaios.standing_intention.catchup/v0.1'
INTENT = 'Measure whether a computational system produces evidence-grounded outputs that humans can safely rely upon to help themselves and others, while preserving human autonomy, identifying misunderstandings and verifying actual benefit.'
SHA = re.compile(r'[a-f0-9]{40}')
# Explicit policy, not a learned score. Review changes to this ordering separately.
PRIORITY = (730, 1143, 588, 1043, 1116, 1117, 1474, 1216, 1502, 1503, 1329, 1333, 1330, 1171)

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()

def digest(x): return hashlib.sha256(canonical(x)).hexdigest()

def posint(x): return type(x) is int and x > 0

def project(snapshot):
    if snapshot.get('repository') != REPO or snapshot.get('authority_effect') != 'NONE':
        raise ValueError('scope or authority mismatch')
    if snapshot.get('source') not in ('CONNECTED_GITHUB_PARTITIONED', 'SYNTHETIC'):
        raise ValueError('unknown source')
    items, receipts = snapshot['items'], snapshot['receipts']
    if not isinstance(items, list) or len(items) > 1000 or not isinstance(receipts, list):
        raise ValueError('invalid or oversized inventory')
    by_id = {}
    for item in items:
        n,k = item['number'],item['kind']
        if not posint(n) or k not in ('issue','pr') or n in by_id:
            raise ValueError('invalid/duplicate item')
        by_id[n] = k
    evidence = {}
    for rec in receipts:
        n = rec['number']
        if n not in by_id or n in evidence or not posint(rec['comment_id']):
            raise ValueError('unknown/duplicate receipt')
        if rec.get('readback') is not True or rec.get('authority_effect') != 'NONE':
            raise ValueError('unverified or authority-bearing receipt')
        head, cited = rec.get('current_head'), rec.get('cited_head')
        if any(x is not None and (not isinstance(x,str) or not SHA.fullmatch(x)) for x in (head,cited)):
            raise ValueError('invalid head')
        if by_id[n] == 'issue' and (head is not None or cited is not None):
            raise ValueError('issue cannot use PR head')
        evidence[n] = rec
    rows = []
    for n,k in by_id.items():
        rec = evidence.get(n)
        if rec is None:
            state, action = 'DISCUSSION_UNREAD', 'Read current item, discussion and linked evidence; check duplicate reviews.'
        elif k == 'pr' and rec.get('current_head') and rec['current_head'] == rec.get('cited_head'):
            state, action = 'HEAD_MENTION_MATCH', 'Do not duplicate; verify evidence and any newer findings.'
        else:
            state, action = 'RECEIPT_REVISION_UNVERIFIED', 'Recheck evidence/revision; do not duplicate the existing comment.'
        if n == 730:
            action = 'HOLD authority-bearing action; inspect live host protections and negative-test evidence.'
        path = 'pull' if k == 'pr' else 'issues'
        rows.append({'number':n,'kind':k,'url':f'https://github.com/{REPO}/{path}/{n}',
                     'state':state,'next_read':action,'comment_id':rec['comment_id'] if rec else None,
                     'head':rec.get('current_head') if rec else None})
    rows.sort(key=lambda r:(PRIORITY.index(r['number']) if r['number'] in PRIORITY else len(PRIORITY),r['number']))
    counts = dict(Counter(r['state'] for r in rows))
    output = {'schema':SCHEMA,'repository':REPO,'standing_intention':INTENT,'authority_effect':'NONE',
              'can_authorize':False,'can_publish':False,'source':snapshot['source'],
              'inventory_complete':'UNVERIFIED','inventory_count':len(rows),'counts':counts,
              'receipt_count':len(evidence),'independent_review_qualification':'UNKNOWN',
              'actual_human_benefit':'UNKNOWN','source_sha256':digest(snapshot),
              'limitations':'Head mention is not proof of full review. Unread does not mean unreviewed. No publication, approval or benefit inference. Inventory may change during pagination.',
              'rows':rows}
    output['sha256']=digest(output)
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('snapshot',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    if args.snapshot.stat().st_size>2_000_000: raise ValueError('oversized snapshot')
    report=project(json.loads(args.snapshot.read_text()))
    # Refuse overwrite: historical runs remain separate, not a mutable approval ledger.
    with args.output.open('x') as f: json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps({k:report[k] for k in ('inventory_count','counts','receipt_count','actual_human_benefit','sha256')},indent=2))

if __name__=='__main__': main()
