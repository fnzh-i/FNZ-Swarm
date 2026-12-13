#!/usr/bin/env python3
"""Bounded deterministic microbenchmark; NOT a model-quality comparison."""
import json
from pathlib import Path
import platform
import resource
import statistics
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from core.control import route

samples=[]
for _ in range(1000):
    start=time.perf_counter_ns()
    route(capability='C1')
    samples.append(time.perf_counter_ns()-start)
root=Path(__file__).resolve().parent.parent
storage=sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts)
print(json.dumps({'kind':'deterministic in-process microbenchmark; no model calls',
 'platform':platform.system()+' '+platform.machine(), 'python':platform.python_version(),
 'samples':len(samples),'route_median_ns':statistics.median(samples),
 'route_p95_ns':sorted(samples)[949], 'source_bytes_including_logo_and_docs':storage,
 'process_maxrss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),
 'mandatory_fnz_idle_processes':0,'extra_api_requests':0,'api_spend_usd':0,
 'native_model_comparison':'pending equivalent-task baseline',
 'subscription_allowance':None,'tokens':None},indent=2))
