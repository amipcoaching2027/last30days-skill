#!/usr/bin/env python3
"""Synthetic class demo: actual engine CLI, offline attribution audit, no models."""

import json
import argparse
import statistics
import subprocess
import sys
import time
from pathlib import Path

parser = argparse.ArgumentParser(description='Run a synthetic, network-disabled evidence audit demonstration. No model downloads.')
parser.add_argument('--output-dir', type=Path, default=Path('work/evidence-demo'))
args = parser.parse_args()
repo = Path(__file__).resolve().parents[1]
scripts = repo / 'skills/last30days/scripts'
output = args.output_dir.resolve()
output.mkdir(parents=True, exist_ok=True)
base = output
python = Path(sys.executable)
sys.path.insert(0, str(scripts))
import evidence_audit

# Run the actual engine CLI with fixture retrieval and a process-local network ban.
wrapper = '''import runpy, socket, sys
from pathlib import Path
engine = Path(sys.argv[1])
sys.argv = sys.argv[1:]
sys.path.insert(0, str(engine.parent))
def deny(*args, **kwargs):
    raise RuntimeError("The class demo forbids network access")
socket.create_connection = deny
socket.getaddrinfo = deny
socket.socket.connect = deny
socket.socket.sendto = deny
runpy.run_path(str(engine), run_name="__main__")
'''
env = {
    'PATH': '/usr/bin:/bin',
    'LAST30DAYS_CONFIG_DIR': str(base / 'work/demo-config'),
    'LAST30DAYS_SKIP_KEYCHAIN': '1',
    'PASSWORD_STORE_DIR': str(base / 'work/empty-password-store'),
    'LAST30DAYS_ENGINE': 'python',
    'LAST30DAYS_REASONING_PROVIDER': 'local',
    'LAST30DAYS_LIBRARY_CONTEXT': 'off',
    'FROM_BROWSER': 'off',
    'BROWSER_CONSENT': 'false',
}
command = [str(python), '-c', wrapper, str(scripts / 'last30days.py'),
           'Synthetic classroom demo: AI coding agents', '--mock', '--auto-resolve',
           '--research-only', '--no-research-persistence', '--no-browser-cookies',
           '--emit=json', '--json-profile=evidence']
result = subprocess.run(command, cwd=repo, env=env, capture_output=True, text=True, timeout=45)
(output / 'demo-engine.log').write_text(result.stderr)
if result.returncode:
    print(result.stderr[-4000:])
    raise SystemExit(result.returncode)
packet = json.loads(result.stdout)
(output / 'demo-evidence.json').write_text(json.dumps(packet, indent=2))
row = next(row for row in packet['evidence'] if row['excerpt'].strip())
quote = row['excerpt'][:120]
claims = {'packet_id': packet['packet_id'], 'claims': [{
    'claim_id': 'C1',
    'text': 'Synthetic demo: the retrieved fixture contains the quoted text.',
    'citations': [{'evidence_id': row['evidence_id'], 'quote': quote}],
}]}
(output / 'demo-claims.json').write_text(json.dumps(claims, indent=2))
cli = subprocess.run([str(python), str(scripts / 'evidence_audit.py'),
    '--evidence', str(output / 'demo-evidence.json'), '--claims', str(output / 'demo-claims.json')],
    cwd=repo, env=env, capture_output=True, text=True, timeout=5)
assert cli.returncode == 0, cli.stderr
(output / 'demo-audit.json').write_text(cli.stdout)
broken = json.loads(json.dumps(claims))
broken['claims'][0]['citations'][0]['quote'] = 'THIS IS AN INVENTED QUOTE FOR THE CLASS DEMO.'
(output / 'demo-claims-invented.json').write_text(json.dumps(broken, indent=2))
failed = subprocess.run([str(python), str(scripts / 'evidence_audit.py'),
    '--evidence', str(output / 'demo-evidence.json'), '--claims', str(output / 'demo-claims-invented.json')],
    cwd=repo, env=env, capture_output=True, text=True, timeout=5)
assert failed.returncode == 1, failed.stderr
(output / 'demo-audit-invented.json').write_text(failed.stdout)
timings = []
for _ in range(100):
    started = time.perf_counter()
    evidence_audit.audit_claims(packet, claims)
    timings.append((time.perf_counter() - started) * 1000)
measurements = {
    'dataset': 'synthetic fixture demonstration; not held-out research evaluation',
    'engine': 'actual last30days CLI with --mock and network calls denied',
    'evidence_count': len(packet['evidence']),
    'valid_attribution_exit': cli.returncode,
    'invented_quote_exit': failed.returncode,
    'audit_repetitions': len(timings),
    'audit_p50_ms': statistics.median(timings),
    'audit_p95_ms': sorted(timings)[94],
    'audit_api_calls': 0, 'audit_api_cost_usd': 0, 'audit_externally_transmitted_bytes': 0,
    'semantic_accuracy': 'not measured', 'live_research_accuracy': 'not measured',
    'models_downloaded': 0,
}
(output / 'demo-measurements.json').write_text(json.dumps(measurements, indent=2))
print(json.dumps(measurements, indent=2))
