import argparse
import asyncio
import json
import math
import sys
import time
from datetime import datetime, timezone
from uuid import uuid4

import httpx


async def benchmark(args):
    run_id = uuid4().hex
    timestamp = datetime.now(timezone.utc).isoformat()
    endpoint = f"{args.base_url.rstrip('/')}/events/bulk"
    semaphore = asyncio.Semaphore(args.concurrency)
    latencies_ms = []
    failures = []
    created_events = 0

    async with httpx.AsyncClient(timeout=args.timeout) as client:

        async def send_batch(request_number):
            batch = [
                {
                    "event_id": f"bench-{run_id}-{request_number}-{event_number}",
                    "tenant_id": "benchmark",
                    "source": "benchmark",
                    "event_type": "benchmark",
                    "timestamp": timestamp,
                    "payload": {}
                }
                for event_number in range(args.batch_size)
            ]

            async with semaphore:
                started = time.perf_counter()
                try:
                    response = await client.post(
                        endpoint,
                        json={"events": batch}
                    )
                except httpx.HTTPError as error:
                    return time.perf_counter() - started, 0, str(error)

            elapsed = time.perf_counter() - started
            if not response.is_success:
                return (
                    elapsed,
                    0,
                    f"HTTP {response.status_code}: {response.text[:500]}"
                )

            try:
                body = response.json()
                count = body["created_count"]
                if not isinstance(count, int):
                    raise ValueError("created_count is not an integer")
            except (ValueError, KeyError, TypeError) as error:
                return elapsed, 0, f"Invalid response body: {error}"

            return elapsed, count, None

        started = time.perf_counter()
        results = await asyncio.gather(
            *(send_batch(request_number) for request_number in range(args.requests))
        )
        total_seconds = time.perf_counter() - started

    for elapsed, count, error in results:
        latencies_ms.append(elapsed * 1000)
        created_events += count
        if error is not None:
            failures.append(error)

    ordered_latencies = sorted(latencies_ms)

    def percentile(value):
        rank = max(1, math.ceil(value * len(ordered_latencies)))
        return round(ordered_latencies[rank - 1], 2)

    report = {
        "endpoint": endpoint,
        "requests": args.requests,
        "concurrency": args.concurrency,
        "batch_size": args.batch_size,
        "attempted_events": args.requests * args.batch_size,
        "created_events": created_events,
        "elapsed_seconds": round(total_seconds, 3),
        "requests_per_second": round(args.requests / total_seconds, 2),
        "created_events_per_second": round(created_events / total_seconds, 2),
        "request_latency_ms": {
            "p50": percentile(0.50),
            "p95": percentile(0.95),
            "max": round(ordered_latencies[-1], 2)
        },
        "failed_requests": len(failures),
        "errors": failures
    }
    print(json.dumps(report, indent=2))
    return bool(failures)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Benchmark the POST /events/bulk API."
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="Service base URL (default: http://127.0.0.1:8000)"
    )
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()

    if args.requests < 1:
        parser.error("--requests must be at least 1")
    if args.concurrency < 1:
        parser.error("--concurrency must be at least 1")
    if not 1 <= args.batch_size <= 5000:
        parser.error("--batch-size must be between 1 and 5000")
    if args.timeout <= 0:
        parser.error("--timeout must be greater than 0")

    return args


if __name__ == "__main__":
    try:
        failed = asyncio.run(benchmark(parse_args()))
    except KeyboardInterrupt:
        print("Benchmark interrupted.", file=sys.stderr)
        raise SystemExit(130)
    raise SystemExit(1 if failed else 0)
