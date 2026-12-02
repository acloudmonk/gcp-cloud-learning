import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from threading import Barrier
from urllib.request import Request, urlopen
from uuid import uuid4


def read_count(base_url):
    with urlopen(f"{base_url}/count", timeout=60) as response:
        return json.load(response)["count"]


def deliver(base_url, source, event_id):
    request = Request(
        f"{base_url}/",
        data=b'{"message":{"data":"c3ludGhldGlj"}}',
        headers={
            "Content-Type": "application/json",
            "ce-specversion": "1.0",
            "ce-source": source,
            "ce-id": event_id,
            "ce-type": "google.cloud.pubsub.topic.v1.messagePublished",
        },
    )
    with urlopen(request, timeout=60) as response:
        if response.status != HTTPStatus.NO_CONTENT:
            raise RuntimeError(f"Expected HTTP 204, got {response.status}")


def expect_count(base_url, expected):
    actual = read_count(base_url)
    if actual != expected:
        raise RuntimeError(f"Expected count {expected}, got {actual}")
    print(f"Verified count {actual}.")


def replay(base_url):
    start = read_count(base_url)
    run_id = uuid4().hex
    source = "//pubsub.googleapis.com/projects/demo-lab19/topics/synthetic"
    deliver(base_url, source, f"{run_id}-sequential")
    deliver(base_url, source, f"{run_id}-sequential")
    expect_count(base_url, start + 1)

    barrier = Barrier(2, timeout=10)
    concurrent_id = f"{run_id}-concurrent"

    def concurrent_delivery():
        barrier.wait()
        deliver(base_url, source, concurrent_id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(concurrent_delivery) for _ in range(2)]
        for request in requests:
            request.result()
    expect_count(base_url, start + 2)

    deliver(base_url, f"{source}-other", concurrent_id)
    expect_count(base_url, start + 3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay synthetic CloudEvents against the lab receiver.")
    parser.add_argument("base_url", help="Receiver URL, such as http://127.0.0.1:8089")
    replay(parser.parse_args().base_url.rstrip("/"))
