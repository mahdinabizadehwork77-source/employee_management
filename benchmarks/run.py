"""Measure sequential HTTP request latency against a running provider."""
import argparse
import statistics
import time
import tracemalloc
import httpx
parser=argparse.ArgumentParser()
parser.add_argument("--url",default="http://localhost:8000")
parser.add_argument("--requests",type=int,default=200)
args=parser.parse_args()
if args.requests < 1: parser.error("requests must be positive")
with httpx.Client(base_url=args.url) as client:
    path="/api/v1/employees?limit=50"
    for _ in range(10): client.get(path).raise_for_status()
    times=[]
    tracemalloc.start()
    for _ in range(args.requests):
        start=time.perf_counter()
        client.get(path).raise_for_status()
        times.append((time.perf_counter()-start)*1000)
    _, peak=tracemalloc.get_traced_memory()
    print({"requests":len(times),"median_ms":statistics.median(times),"p95_ms":sorted(times)[int(.95*(len(times)-1))],"client_peak_bytes":peak})
