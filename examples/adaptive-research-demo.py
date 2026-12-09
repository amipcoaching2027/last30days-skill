#!/usr/bin/env python3
"""Exercise the real adaptive CLI with synthetic callbacks and network disabled."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("work/adaptive-research-demo"))
    args = parser.parse_args(argv)
    repo = Path(__file__).resolve().parents[1]
    scripts = repo / "skills" / "last30days" / "scripts"
    destination = args.output_dir.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    wrapper = '''import runpy, socket, sys
from pathlib import Path
target = Path(sys.argv[1])
sys.argv = sys.argv[1:]
sys.path.insert(0, str(target.parent))
def deny(*args, **kwargs):
    raise RuntimeError("Synthetic demo forbids network access")
socket.create_connection = deny
socket.getaddrinfo = deny
socket.socket.connect = deny
socket.socket.connect_ex = deny
socket.socket.sendto = deny
runpy.run_path(str(target), run_name="__main__")
'''
    command = [sys.executable, "-I", "-c", wrapper, str(scripts / "research_agent.py"),
               "Synthetic classroom accuracy investigation", "--demo", "--emit", "json"]
    isolated = {"PATH": "/usr/bin:/bin", "LAST30DAYS_ENGINE": "python",
                "LAST30DAYS_SKIP_KEYCHAIN": "1", "FROM_BROWSER": "off",
                "BROWSER_CONSENT": "false", "LAST30DAYS_LIBRARY_CONTEXT": "off",
                "LAST30DAYS_CONFIG_DIR": str(destination / "work" / "empty-config"),
                "PASSWORD_STORE_DIR": str(destination / "work" / "empty-password-store")}
    started = time.perf_counter()
    result = subprocess.run(command, cwd=repo, env=isolated, capture_output=True, text=True, timeout=60)
    elapsed_ms = (time.perf_counter() - started) * 1000
    if result.returncode:
        raise SystemExit(f"Synthetic adaptive demo failed (exit {result.returncode}).")
    report = json.loads(result.stdout)
    if not report.get("demo") or report["stop_reason"] != "coverage_complete":
        raise SystemExit("Synthetic demo did not complete its expected workflow.")
    sys.path.insert(0, str(scripts))
    import evidence_audit
    from lib.research_controller import render_markdown

    audit = evidence_audit.audit_claims(report["evidence_packet"], report["claim_ledger"])
    if audit["structural_status"] != "valid" or len(report["history"]) < 2:
        raise SystemExit("Synthetic demonstration did not preserve its citation/follow-up contract.")
    measurements = {
        "dataset": "synthetic fixture and scripted semantic judgments; not held-out research evaluation",
        "execution": "actual research_agent.py --demo with network disabled",
        "outcome": report["stop_reason"], "rounds": len(report["history"]),
        "end_to_end_elapsed_ms": round(elapsed_ms, 3),
        "controller_metrics": report["metrics"],
        "citation_structural_status": audit["structural_status"],
        "live_semantic_accuracy": "not measured", "live_research_accuracy": "not measured",
        "models_downloaded": 0,
    }
    (destination / "adaptive-demo.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (destination / "adaptive-demo.md").write_text(render_markdown(report), encoding="utf-8")
    (destination / "adaptive-demo-metrics.json").write_text(json.dumps(measurements, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(measurements, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
