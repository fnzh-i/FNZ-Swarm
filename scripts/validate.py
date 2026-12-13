#!/usr/bin/env python3
"""Dependency-free distribution integrity and skill structure checks."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent


def validate():
    errors = []
    frozen = json.loads((ROOT/'registries/frozen.json').read_text())
    for file, expected in frozen.items():
        if hashlib.sha256((ROOT/file).read_bytes()).hexdigest() != expected:
            errors.append('frozen source changed: '+file)
    registry = json.loads((ROOT/'registries/requirements.json').read_text())
    if [r['id'] for r in registry] != list(range(1,83))+['SIOP']:
        errors.append('requirement IDs must be 1..82 plus SIOP')
    allowed = {'verified','implemented but unverified','partial','deferred','blocked'}
    for row in registry:
        if row['status'] not in allowed or not row['evidence'] or not row['remaining']:
            errors.append('invalid traceability row: '+str(row['id']))
        for file in row['files']:
            if not (ROOT/file).is_file():
                errors.append('missing requirement source: '+file)
    skills = sorted((ROOT/'skills').glob('*/SKILL.md'))
    for file in skills:
        text = file.read_text()
        match = re.match(r'---\nname: ([a-z0-9]+(?:-[a-z0-9]+)*)\ndescription: ([^\n]+)\n---\n',text)
        if not match or match.group(1) != file.parent.name or len(match.group(1)) > 64 or len(match.group(2)) > 1024:
            errors.append('invalid skill metadata: '+str(file))
        for target in re.findall(r'\]\(([^)#]+)\)',text):
            if '://' not in target and not (file.parent/target).is_file():
                errors.append('broken skill reference: '+target)
    if len(skills) != 26:
        errors.append('expected main + 12 mode + 9 role + 4 family skills')
    profiles = list((ROOT/'agents').glob('*.toml'))
    if len(profiles) != 9:
        errors.append('expected nine native profiles')
    for profile in profiles:
        text = profile.read_text()
        if re.search(r'^model(?:_reasoning_effort)?\s*=', text, re.M):
            errors.append('profile silently overrides inherited model: '+profile.name)
    print(json.dumps({'errors':errors,'skills':len(skills),'profiles':len(profiles),'requirements':len(registry)},indent=2))
    return not errors


if __name__ == '__main__':
    raise SystemExit(0 if validate() else 1)
