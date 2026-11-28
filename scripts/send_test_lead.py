#!/usr/bin/env python3
"""Отправляет тестовую заявку на webhook n8n. Зависимостей нет, только стандартная библиотека."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"

PRESETS = {
    "hot": SAMPLES / "lead_hot.json",
    "warm": SAMPLES / "lead_warm.json",
    "cold": SAMPLES / "lead_cold.json",
    "invalid": SAMPLES / "lead_invalid.json",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Отправить тестовую заявку на webhook сценария Lead intake and scoring."
    )
    parser.add_argument(
        "--url",
        default="http://localhost:5678/webhook/lead",
        help="URL webhook (по умолчанию production-путь /webhook/lead; "
        "для теста из редактора используйте /webhook-test/lead)",
    )
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default="hot",
        help="Готовый пример из samples/",
    )
    parser.add_argument(
        "--file",
        type=Path,
        help="Свой JSON с заявкой (вместо --preset)",
    )
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser.parse_args()


def load_payload(args: argparse.Namespace) -> dict:
    path = args.file if args.file is not None else PRESETS[args.preset]
    if not path.exists():
        raise SystemExit(f"файл не найден: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("ожидался JSON-объект")
    return data


def main() -> None:
    args = parse_args()
    payload = load_payload(args)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        args.url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    print(f"POST {args.url}")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            raw = response.read()
            print(f"\nHTTP {response.status}")
            print(raw.decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        print(f"\nHTTP {exc.code}", file=sys.stderr)
        print(raw.decode("utf-8", errors="replace"), file=sys.stderr)
        raise SystemExit(1)
    except urllib.error.URLError as exc:
        raise SystemExit(f"не удалось подключиться: {exc.reason}") from exc


if __name__ == "__main__":
    main()
