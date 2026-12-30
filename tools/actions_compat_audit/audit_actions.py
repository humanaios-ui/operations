#!/usr/bin/env python3
"""Read-only GitHub Actions compatibility triage. Never execute workflow code."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import yaml


class Loader(yaml.BaseLoader):
    """Preserve YAML 'on' and scalar spellings; refuse duplicate mapping keys."""


def mapping(loader, node):
    result = {}
    for key, value in node.value:
        k = loader.construct_object(key)
        if not isinstance(k, str) or k in result:
            raise ValueError(f'Unsupported or duplicate YAML key: {k!r}')
        result[k] = loader.construct_object(value, deep=True)
    return result


Loader.add_constructor('tag:yaml.org,2002:map', mapping)


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def parse(raw):
    obj = yaml.load(raw, Loader=Loader)
    if not isinstance(obj, dict) or not isinstance(obj.get('jobs'), dict):
        raise ValueError('Expected a workflow mapping with jobs')
    return obj


def events(doc):
    value = doc.get('on', {})
    return sorted(value if isinstance(value, (dict, list)) else [value])


def permissions(value):
    if value is None:
        return 'unknown'
    if value == 'read-all':
        return 'read'
    if value == 'write-all':
        return 'write'
    if isinstance(value, dict) and all(v in ('read', 'none', 'write') for v in value.values()):
        return 'write' if 'write' in value.values() else 'read'
    return 'unknown'


def schedule_only(job):
    # Deliberately narrow: unknown expressions never imply read-only safety.
    cond = job.get('if', '').strip().removeprefix('${{').removesuffix('}}').strip()
    return bool(re.fullmatch(r"(?:always\(\)\s*&&\s*)?github\.event_name\s*==\s*'schedule'(?:\s*&&\s*needs\.[\w-]+\.result\s*==\s*'failure')?", cond))


def inspect_pair(path, before, after, contracts):
    old, new = parse(before), parse(after)
    normalized = deepcopy(new)
    out = {'path': path, 'base_blob': blob(before), 'head_blob': blob(after), 'events': events(new),
           'workflow_permissions': permissions(new.get('permissions')), 'jobs': [], 'changes': [], 'flags': []}
    for jobid, job in new['jobs'].items():
        if not isinstance(job, dict):
            raise ValueError('Unsupported job structure')
        scope = permissions(job.get('permissions', new.get('permissions')))
        scheduled = schedule_only(job)
        out['jobs'].append({'id': jobid, 'permissions': scope, 'schedule_only_recognized': scheduled,
                            'runner': job.get('runs-on'), 'reusable_workflow': job.get('uses')})
        oldsteps = old['jobs'].get(jobid, {}).get('steps', [])
        for i, step in enumerate(job.get('steps', [])):
            if i >= len(oldsteps) or 'uses' not in step or 'uses' not in oldsteps[i]:
                continue
            a, b = oldsteps[i]['uses'], step['uses']
            if a == b:
                continue
            normalized['jobs'][jobid]['steps'][i]['uses'] = a
            name, sep, ref = b.rpartition('@')
            inp = step.get('with', {})
            if not isinstance(inp, dict):
                raise ValueError('Unsupported with mapping')
            flags = []
            if not sep or a.rpartition('@')[0].lower() != name.lower():
                flags.append('action_identity_changed')
            contract = contracts.get(b)
            if not contract:
                flags.append('unknown_contract')
                unsupported, missing, runtime = [], [], None
            else:
                unsupported = sorted(set(inp) - set(contract['inputs']))
                missing = sorted(k for k in contract['required'] if not inp.get(k))
                runtime = contract['runtime']
                if unsupported: flags.append('unsupported_input')
                if missing: flags.append('missing_required_input')
                if runtime == 'node24' and job.get('runs-on') not in ('ubuntu-latest', 'ubuntu-24.04'):
                    flags.append('runner_compatibility_unverified')
            if not re.fullmatch('[0-9a-fA-F]{40}', ref): flags.append('mutable_ref')
            if scope == 'unknown': flags.append('permissions_unknown')
            if scope == 'write': flags.append('scheduled_write_path' if scheduled else 'write_path_review')
            if name.lower() == 'actions/checkout':
                if set(out['events']) & {'pull_request_target', 'workflow_run'}:
                    flags.append('privileged_checkout_review')
                if inp.get('allow-unsafe-pr-checkout', 'false').lower() != 'false':
                    flags.append('unsafe_checkout_opt_in_or_expression')
                if inp.get('persist-credentials', 'true').lower() != 'false':
                    flags.append('credentials_not_explicitly_disabled')
            if name.lower() == 'actions/upload-artifact':
                if inp.get('if-no-files-found', 'warn') != 'error': flags.append('missing_artifact_not_fail_closed')
                if inp.get('archive', 'true') != 'true': flags.append('archive_behavior_review')
            if name.lower() == 'actions/setup-node' and inp.get('package-manager-cache', 'true') != 'false' and 'cache' not in inp:
                flags.append('conditional_automatic_cache')
            if name.lower() == 'actions/github-script' and re.search(r"require\s*\(\s*['\"]@actions/github['\"]", inp.get('script', '')):
                flags.append('legacy_actions_github_require')
            if step.get('continue-on-error', 'false') != 'false': flags.append('advisory_step')
            out['changes'].append({'job': jobid, 'step_index': i, 'old': a, 'new': b, 'runtime': runtime,
                 'input_keys': sorted(inp), 'unsupported_inputs': unsupported, 'missing_required_inputs': missing,
                 'permissions': scope, 'runner': job.get('runs-on'), 'explicit_checkout_ref': name.lower() == 'actions/checkout' and 'ref' in inp,
                 'flags': sorted(flags)})
    if normalized != old:
        out['flags'].append('non_reference_semantic_change')
    return out


OLD_COMMENTS = {
 '11bd71901bbe5b1630ceea73d27597364c9af683': ' # v4.2.2',
 '11d5960a326750d5838078e36cf38b85af677262': ' # v4.4.0',
 'a26af69be951a213d495a4c3e4e4022e16d87065': ' # v5.6.0',
 'ea165f8d65b6e75b540449e92b4886f43607fa02': ' # v4.6.2',
}


def reconstruct(record, raw):
    if blob(raw) != record['head_blob']:
        raise ValueError(f"Head blob mismatch: {record['path']}")
    lines = raw.decode('utf-8').splitlines(keepends=True)
    seen = set()
    for c in record['changes']:
        i = c['line'] - 1
        if i in seen: raise ValueError('Repeated patch line')
        seen.add(i)
        m = re.fullmatch(r'(\s*(?:-\s*)?uses:\s*)' + re.escape(c['new']) + r'(?:[ \t]+#[^\r\n]*)?(\r?\n)?', lines[i])
        if not m: raise ValueError(f"Patch line mismatch: {record['path']}:{i+1}")
        comment = c.get('old_comment', OLD_COMMENTS.get(c['old'].rpartition('@')[2], ''))
        lines[i] = m[1] + c['old'] + comment + (m[2] or '')
    old = ''.join(lines).encode('utf-8')
    if not re.fullmatch('[0-9a-f]{7,40}', record['base_blob_prefix']) or not blob(old).startswith(record['base_blob_prefix']):
        raise ValueError(f"Reconstructed base blob mismatch: {record['path']} ({blob(old)})")
    return old


def summarize(results, base, head, mode, outside=()):
    edits = [c for f in results for c in f['changes']]
    flags = Counter(x for f in results for x in f['flags'])
    flags.update(x for c in edits for x in c['flags'])
    return {'schema': 'humanaios.actions-compat-audit.v0.1', 'mode': mode, 'base': base, 'head': head,
            'files': len(results), 'edits': len(edits), 'actions': dict(sorted(Counter(c['new'].rpartition('@')[0] for c in edits).items())),
            'flags': dict(sorted(flags.items())), 'workflow_permissions': dict(Counter(f['workflow_permissions'] for f in results)),
            'pull_request_workflows': sum('pull_request' in f['events'] for f in results),
            'privileged_trigger_workflows': sum(bool(set(f['events']) & {'pull_request_target','workflow_run'}) for f in results),
            'explicit_checkout_refs': sum(c['explicit_checkout_ref'] for c in edits), 'runner_labels': sorted(set(str(c['runner']) for c in edits)),
            'outside_workflow_changes_not_audited': list(outside), 'workflows': results,
            'authority_effect': 'NONE', 'independent_review_required': True,
            'status': 'STATIC_CHECKS_ONLY', 'runtime_execution': 'NOT_PERFORMED'}


def snapshot_mode(path, sources):
    s = json.loads(path.read_text())
    results = []
    if len({f['path'] for f in s['files']}) != s['expected_files']:
        raise ValueError('Snapshot file count mismatch')
    for f in s['files']:
        raw = (sources / Path(f['path']).name).read_bytes()
        old = reconstruct(f, raw)
        r = inspect_pair(f['path'], old, raw, s['contracts'])
        if Counter((c['old'], c['new']) for c in r['changes']) != Counter((c['old'], c['new']) for c in f['changes']):
            raise ValueError('Parsed edits do not match snapshot')
        results.append(r)
    report = summarize(results, s['base'], s['head'], 'verified_head_blobs_reconstructed_base_prefixes')
    if report['edits'] != s['expected_edits']: raise ValueError('Edit count mismatch')
    return report


def git_mode(repo, base, head, contracts):
    def git(*args):
        return subprocess.check_output(['git','-C',str(repo),*args])
    # Resolve commit IDs first; never check out or execute anything.
    base, head = (git('rev-parse','--verify','--end-of-options', x+'^{commit}').decode().strip() for x in (base,head))
    paths = git('diff','--name-only','-z','--no-renames',base,head,'--').decode().split('\0')
    results, outside = [], []
    for path in sorted(p for p in paths if p):
        if not re.fullmatch(r'\.github/workflows/[^/]+\.ya?ml',path):
            outside.append(path); continue
        # Added/deleted files fail closed instead of pretending to qualify them.
        results.append(inspect_pair(path,git('show',base+':'+path),git('show',head+':'+path),contracts))
    return summarize(results, base, head, 'local_git_objects', outside)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    p.add_argument('--snapshot',type=Path,default=here/'snapshot.json')
    p.add_argument('--sources',type=Path,default=here/'sources')
    p.add_argument('--repo',type=Path); p.add_argument('--base'); p.add_argument('--head')
    p.add_argument('--strict',action='store_true',help='Exit 2 on unsupported or unresolved static contract checks; never grants approval.')
    a = p.parse_args()
    if a.repo:
        if not a.base or not a.head: p.error('--repo requires --base and --head')
        result = git_mode(a.repo,a.base,a.head,json.loads(a.snapshot.read_text())['contracts'])
    else:
        result = snapshot_mode(a.snapshot,a.sources)
    print(json.dumps(result,indent=2,sort_keys=True))
    blockers = {'non_reference_semantic_change','action_identity_changed','unknown_contract','unsupported_input','missing_required_input','runner_compatibility_unverified','unsafe_checkout_opt_in_or_expression','privileged_checkout_review','legacy_actions_github_require','permissions_unknown','write_path_review','scheduled_write_path'}
    return 2 if a.strict and (blockers & set(result['flags']) or result['outside_workflow_changes_not_audited']) else 0


if __name__ == '__main__':
    raise SystemExit(main())
