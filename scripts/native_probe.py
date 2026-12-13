#!/usr/bin/env python3
"""Native metadata probe: isolated by default, no inference or config edits."""
import json
import argparse
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import tempfile
import time
import re


def profiles_in_prompt(prompt, candidates):
    """Read role descriptors only from the native spawn tool, never skill text."""
    names = set()
    def visit(value):
        if isinstance(value, dict):
            if value.get('name') == 'spawn_agent':
                field = value.get('parameters', {}).get('properties', {}).get('agent_type', {})
                names.update(re.findall(r'^(fnz-[a-z0-9-]+):\s*\{\s*$', field.get('description', ''), re.M))
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)
    visit(prompt)
    return sorted(names.intersection(candidates))


def probe(installed=False):
    repo = Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory(prefix='fnz-native-') as temporary:
        root = Path(temporary)
        home = Path(os.environ.get('CODEX_HOME', Path.home()/'.codex')) if installed else root/'codex'
        if not installed:
            home.mkdir()
            shutil.copytree(repo/'skills', home/'skills')
            shutil.copytree(repo/'agents', home/'agents')
        # No auth copied. This subprocess only lists local metadata.
        env = dict(os.environ, CODEX_HOME=str(home))
        if not installed:
            env['HOME'] = str(root)
        process = subprocess.Popen(['codex', 'app-server'], cwd=root, env=env,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True, bufsize=1)
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)

        def rpc(ident, method, params):
            process.stdin.write(json.dumps({'id': ident, 'method': method, 'params': params})+'\n')
            process.stdin.flush()
            deadline = time.monotonic()+20
            while time.monotonic() < deadline:
                if not selector.select(timeout=1):
                    continue
                line = process.stdout.readline()
                if not line:
                    raise RuntimeError('native server exited')
                response = json.loads(line)
                if response.get('id') == ident:
                    if 'error' in response:
                        raise RuntimeError(str(response['error']))
                    return response['result']
            raise RuntimeError('native probe timed out')

        try:
            initialized = rpc(1, 'initialize', {'clientInfo': {'name': 'fnz-audit', 'version': '0.1.0'}})
            process.stdin.write('{"method":"initialized"}\n')
            process.stdin.flush()
            skills = rpc(2, 'skills/list', {'cwds': [str(root)], 'forceReload': True})
            names, errors = [], []
            for entry in skills.get('data', []):
                names.extend(s['name'] for s in entry.get('skills', []) if s['name'].startswith('fnz'))
                errors.extend(entry.get('errors', []))
            prompt = subprocess.run(['codex', 'debug', 'prompt-input', 'Isolated metadata probe.'],
                                    cwd=root, env=env, capture_output=True, text=True, timeout=20)
            profile_names = [p.stem for p in (repo/'agents').glob('*.toml')]
            visible = profiles_in_prompt(json.loads(prompt.stdout), profile_names) if prompt.returncode == 0 else []
            return {'transport': 'live installed app-server stdio',
                    'isolated': not installed, 'inference_calls': 0,
                    'fnz_skills': sorted(names), 'errors': errors,
                    'custom_profiles_visible_in_prompt': visible,
                    'profile_evidence': 'native spawn_agent agent_type role descriptors; excludes skill metadata',
                    'prompt_input_exit': prompt.returncode,
                    'initialize_keys': sorted(initialized),
                    'agent_runtime_selection': 'pending live inference validation'}
        finally:
            selector.close()
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installed', action='store_true', help='Read current installed skill/profile metadata without inference')
    print(json.dumps(probe(parser.parse_args().installed), indent=2))
