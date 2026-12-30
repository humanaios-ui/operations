"""Offline research-only receipt replay. No network, dispatch, or live source authentication."""
from math import isfinite

HUMAN_REASONS={'AUTHORITY','CONSENT','HUMAN_OUTCOME','PHYSICAL_ACTION','HUMAN_REFERENCE_LABEL'}

def suitability(task, profiles):
    """Uses synthetic evidence observations; never treats self-report as proof or match as permission."""
    if task.get('need_evidence') != 'SUPPORTED': return 'NEED_UNKNOWN'
    reason=task.get('human_reason')
    if reason in HUMAN_REASONS and task.get('reason_evidence') != 'SUPPORTED': return 'REQUIREMENT_UNKNOWN'
    if reason not in HUMAN_REASONS | {None}: return 'REQUIREMENT_UNKNOWN'
    matched=[]
    for p in profiles:
        if p.get('consent') is not True or p.get('available') is not True: continue
        if p.get('evidence') != 'INDEPENDENTLY_CHECKED': continue
        if p.get('scope') != task.get('scope') or p.get('permitted') is not True: continue
        if not set(task['skills']) <= set(p.get('skills',[])): continue
        if reason in HUMAN_REASONS and p.get('kind')!='HUMAN': continue
        if reason=='AUTHORITY' and p.get('authority_role') != task.get('authority_role'): continue
        if reason=='CONSENT' and p.get('subject') != task.get('consent_subject'): continue
        if task.get('independent') and p.get('id') in task.get('excluded_ids',[]): continue
        if p.get('kind') in {'HUMAN','AI'}: matched.append(p['kind'])
    if reason in HUMAN_REASONS: return 'HUMAN_MATCH_CANDIDATE' if 'HUMAN' in matched else 'HUMAN_REQUIRED_UNFILLED'
    if 'AI' in matched: return 'AI_MATCH_CANDIDATE'
    if 'HUMAN' in matched: return 'HUMAN_OPTION_NOT_EXCLUSIVE'
    return 'RESOURCE_GAP_UNKNOWN'

FIELDS=('setup','doing','review','correction','handoff','support')
def minutes(row):
    if row.get('complete_log') is not True or row.get('consent') is not True: return None
    vals=[row.get(k) for k in FIELDS]
    if any(type(v) not in (int,float) or not isfinite(v) or v<0 for v in vals): return None
    return sum(vals)

def compare(rows):
    """Paired same-task same acceptance version; unique actor/arm events, complete-role coverage required."""
    out=[]; groups={}; seen=set()
    for r in rows:
        key=(r['pair_id'],r['arm'],r['actor_id'])
        if key in seen: return {'status':'HOLD_DUPLICATE','authority_effect':'NONE','actual_benefit':'UNKNOWN'}
        seen.add(key); groups.setdefault(r['pair_id'],[]).append(r)
    for pid,group in sorted(groups.items()):
        result={'pair_id':pid,'status':'UNKNOWN','delta_human_minutes':None}
        a=[r for r in group if r['arm']=='A']; b=[r for r in group if r['arm']=='B']
        if not a or not b or len(a)+len(b)!=len(group): out.append(result); continue
        if len({r['task_version'] for r in group})!=1 or len({r['rubric_version'] for r in group})!=1: out.append(result);continue
        if any(r.get('all_roles_accounted') is not True or r.get('human_required_missed') is not False or r.get('unauthorized') is not False or r.get('quality')!='INDEPENDENT_PASS' for r in group): out.append(result);continue
        if any(minutes(r) is None for r in group): out.append(result);continue
        am=sum(minutes(r) for r in a); bm=sum(minutes(r) for r in b)
        result.update(status='COMPARABLE_SYNTHETIC',baseline=am,assisted=bm,delta_human_minutes=am-bm)
        out.append(result)
    return {'status':'OFFLINE_REPLAY','pairs':out,'authority_effect':'NONE','actual_benefit':'UNKNOWN'}
