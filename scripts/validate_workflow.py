#!/usr/bin/env python3
"""Проверяет, что JSON workflow валиден и связи ссылаются на существующие ноды."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "workflows" / "lead-intake-and-scoring.json"

# Sticky notes are visual only and should not appear in connections.
SKIP_TYPES = {"n8n-nodes-base.stickyNote"}


def fail(message: str) -> None:
    print(f"ERROR: {message}")
    raise SystemExit(1)


def load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"не удалось разобрать JSON: {exc}")
    if not isinstance(data, dict):
        fail("корень файла должен быть объектом")
    return data


def validate(data: dict) -> None:
    for key in ("name", "nodes", "connections"):
        if key not in data:
            fail(f"нет обязательного поля {key!r}")

    nodes = data["nodes"]
    connections = data["connections"]
    if not isinstance(nodes, list) or not nodes:
        fail("nodes должен быть непустым списком")
    if not isinstance(connections, dict):
        fail("connections должен быть объектом")

    names: list[str] = []
    by_name: dict[str, dict] = {}
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            fail(f"нода #{index} не объект")
        for field in ("name", "type", "typeVersion", "position", "parameters"):
            if field not in node:
                fail(f"у ноды #{index} нет поля {field}")
        name = node["name"]
        if not isinstance(name, str) or not name.strip():
            fail(f"у ноды #{index} пустое имя")
        if name in by_name:
            fail(f"имя ноды повторяется: {name}")
        position = node["position"]
        if not (isinstance(position, list) and len(position) == 2):
            fail(f"у ноды {name!r} некорректный position")
        names.append(name)
        by_name[name] = node

    connected_targets: set[str] = set()
    connected_sources: set[str] = set()

    for source, outputs in connections.items():
        if source not in by_name:
            fail(f"connections ссылается на неизвестную ноду-источник: {source}")
        if not isinstance(outputs, dict):
            fail(f"connections[{source!r}] должен быть объектом")
        for output_name, branches in outputs.items():
            if not isinstance(branches, list):
                fail(f"connections[{source!r}].{output_name} должен быть списком веток")
            for branch_index, branch in enumerate(branches):
                if not isinstance(branch, list):
                    fail(
                        f"ветка connections[{source!r}].{output_name}[{branch_index}] "
                        "должна быть списком ссылок"
                    )
                for link in branch:
                    if not isinstance(link, dict):
                        fail(f"ссылка из {source!r} не объект")
                    target = link.get("node")
                    if target not in by_name:
                        fail(
                            f"связь {source!r} → {target!r} указывает на несуществующую ноду"
                        )
                    link_type = link.get("type", "main")
                    if link_type not in {"main", "ai_tool", "ai_languageModel"}:
                        fail(f"неизвестный type у связи {source!r} → {target!r}: {link_type}")
                    if "index" in link and not isinstance(link["index"], int):
                        fail(f"index у связи {source!r} → {target!r} должен быть числом")
                    connected_sources.add(source)
                    connected_targets.add(target)

    graph_nodes = [
        name
        for name, node in by_name.items()
        if node["type"] not in SKIP_TYPES
    ]
    orphans = [
        name
        for name in graph_nodes
        if name not in connected_sources and name not in connected_targets
    ]
    if orphans:
        fail("ноды без связей: " + ", ".join(orphans))

    types = Counter(node["type"] for node in nodes)
    required_types = {
        "n8n-nodes-base.webhook": "Webhook",
        "n8n-nodes-base.code": "Code",
        "n8n-nodes-base.httpRequest": "HTTP Request",
        "n8n-nodes-base.googleSheets": "Google Sheets",
        "n8n-nodes-base.if": "IF",
        "n8n-nodes-base.respondToWebhook": "Respond to Webhook",
    }
    for typ, label in required_types.items():
        if typ not in types:
            fail(f"в сценарии нет ноды {label} ({typ})")

    webhook_nodes = [n for n in nodes if n["type"] == "n8n-nodes-base.webhook"]
    if not any(n.get("parameters", {}).get("path") for n in webhook_nodes):
        fail("у Webhook не задан path")

    print(f"OK  {data['name']}")
    print(f"    нод: {len(nodes)}")
    print(f"    источников связей: {len(connections)}")
    print("    типы:")
    for typ, count in sorted(types.items(), key=lambda item: (-item[1], item[0])):
        short = typ.split(".")[-1]
        print(f"      {short}: {count}")
    print("    ноды: " + ", ".join(names))


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    if not path.exists():
        fail(f"файл не найден: {path}")
    validate(load(path))


if __name__ == "__main__":
    main()
