#!/usr/bin/env python3
"""t42_classify: decide why an agent stage failed, from structured errors only.

Reads the tail of a stage log and prints one line:  <kind> <wait_seconds>

  rate_limit N   a 429 / rate_limit_error / RESOURCE_EXHAUSTED was reported;
                 N is the provider's retry-after when present, else 0
  transient  N   overloaded (529), 5xx, timeouts reported as structured errors
  fatal      0   auth, billing or request errors that a retry will not fix
  unknown    0   nothing structured found

Why structured only: a worker that writes ABOUT rate limits (notes, reports)
must not make the runner sleep. So plain words like "rate limit" are ignored;
only JSON error objects and HTTP status lines count.

Usage: t42_classify.py LOG [--tail N]     (stdlib only)
"""

from __future__ import annotations

import argparse
import json
import re
import sys

STATUS_KEYS = ("status", "status_code", "statusCode", "http_status", "httpStatus", "api_error_status")
RETRY_KEYS = ("retry_after", "retryAfter", "retry-after", "retry_after_seconds", "retryDelay")
STATUS_KEYS_L = tuple(k.lower() for k in STATUS_KEYS)
RETRY_KEYS_L = tuple(k.lower() for k in RETRY_KEYS)
RATE_TYPES = {
    "rate_limit_error",
    "rate_limit_exceeded",
    "rate_limited",
    "ratelimitexceeded",
    "resource_exhausted",
    "too_many_requests",
    "requests_limit_reached",
}
TRANSIENT_TYPES = {
    "overloaded_error",
    "api_error",
    "server_error",
    "internal_server_error",
    "service_unavailable",
    "unavailable",
    "deadline_exceeded",
    "timeout",
    "gateway_timeout",
    "bad_gateway",
}
FATAL_TYPES = {
    "authentication_error",
    "permission_error",
    "invalid_request_error",
    "not_found_error",
    "insufficient_quota",
    "billing_error",
    "invalid_api_key",
    "unauthenticated",
    "permission_denied",
    "invalid_argument",
    "context_length_exceeded",
}
HTTP_LINE = re.compile(
    r"\b(?:HTTP/\d(?:\.\d)?\s+|\bstatus(?:[ _]code)?\s*[:=]\s*|\berror\s+code:\s*)(\d{3})\b", re.IGNORECASE
)
RANK = {"unknown": 0, "transient": 1, "rate_limit": 2, "fatal": 3}


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(ms|s)?\s*", v)
        if m:
            n = float(m.group(1))
            return n / 1000 if m.group(2) == "ms" else n
    return None


def _kind_from_status(code: int) -> str | None:
    if code == 429:
        return "rate_limit"
    if code in (408, 500, 502, 503, 504, 529):
        return "transient"
    if code in (400, 401, 402, 403, 404, 413):
        return "fatal"
    return None


def _kind_from_type(t: str) -> str | None:
    t = t.strip().lower().replace(" ", "_")
    if t in RATE_TYPES:
        return "rate_limit"
    if t in TRANSIENT_TYPES:
        return "transient"
    if t in FATAL_TYPES:
        return "fatal"
    return None


def _walk(obj, found: list, retry: list, in_error: bool = False):
    """Collect (kind) signals from an error-shaped JSON object."""
    if isinstance(obj, dict):
        errorish = in_error or obj.get("type") == "error" or "error" in obj or obj.get("is_error") is True
        for k, v in obj.items():
            lk = k.lower()
            if errorish and lk in STATUS_KEYS_L + ("code",):
                n = _num(v)
                if n is not None and 100 <= n <= 599:
                    kind = _kind_from_status(int(n))
                    if kind:
                        found.append(kind)
            if (
                errorish
                and lk in ("type", "code", "status", "reason", "error_type", "errortype", "error")
                and isinstance(v, str)
            ):
                kind = _kind_from_type(v)
                if kind:
                    found.append(kind)
            if lk in RETRY_KEYS_L:
                n = _num(v)
                if n is not None:
                    retry.append(n)
            if isinstance(v, (dict, list)):
                _walk(v, found, retry, errorish or lk == "error")
    elif isinstance(obj, list):
        for v in obj:
            _walk(v, found, retry, in_error)


def _json_objects(line: str):
    start = line.find("{")
    while start != -1:
        try:
            obj, _ = json.JSONDecoder().raw_decode(line[start:])
            yield obj
            return
        except json.JSONDecodeError:
            start = line.find("{", start + 1)


def classify(lines: list[str]) -> tuple[str, int]:
    best, wait = "unknown", 0.0
    for line in lines:
        found: list[str] = []
        retry: list[float] = []
        for obj in _json_objects(line):
            _walk(obj, found, retry)
        for m in HTTP_LINE.finditer(line):
            kind = _kind_from_status(int(m.group(1)))
            if kind:
                found.append(kind)
        for kind in found:
            if RANK[kind] >= RANK[best]:
                best = kind
        if found and retry:
            wait = max(wait, max(retry))
    return best, int(wait) if best in ("rate_limit", "transient") else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--tail", type=int, default=60, help="lines from the end to inspect (default 60)")
    args = ap.parse_args(argv)
    try:
        with open(args.log, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()[-args.tail :]
    except OSError:
        print("unknown 0")
        return 0
    kind, wait = classify(lines)
    print(f"{kind} {wait}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
