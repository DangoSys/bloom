"""Parse DSH session JSONL and Harbor ATIF trajectories into assistant-only examples."""

import json
from collections import defaultdict
from pathlib import Path

import datasets
from transformers import AutoTokenizer
from transformers.dynamic_module_utils import get_class_from_dynamic_module


def _text(blocks):
    return "".join(b["text"] for b in blocks if b.get("type") == "text")


def _parse_session(events):
    events.sort(key=lambda e: e.get("seq", 0))
    tools, messages = None, []
    for event in events:
        etype, data = event.get("type"), event.get("data") or {}
        if etype == "request/header" and tools is None:
            raw = (data.get("header") or {}).get("tools") or []
            if raw:
                tools = [
                    {
                        "type": "function",
                        "function": {
                            "name": t["name"],
                            "description": t.get("description", ""),
                            "parameters": t.get("parameters", {}),
                        },
                    }
                    for t in raw
                ]
        elif etype in ("system/message", "user/message"):
            blocks = (
                (data.get("message") or {}) if etype == "system/message" else data
            ).get("content") or []
            if text := _text(blocks).strip():
                messages.append({"role": etype.split("/")[0], "content": text})
        elif etype == "assistant/message":
            blocks = (data.get("message") or {}).get("content") or []
            entry = {"role": "assistant", "content": _text(blocks).strip()}
            if reasoning := "".join(
                b["text"] for b in blocks if b.get("type") == "reasoning"
            ).strip():
                entry["reasoning_content"] = reasoning
            if calls := [
                {
                    "type": "function",
                    "id": b["id"],
                    "function": {
                        "name": b["name"],
                        "arguments": json.loads(b["arguments"]),
                    },
                }
                for b in blocks
                if b.get("type") == "tool-call"
            ]:
                entry["tool_calls"] = calls
            messages.append(entry)
        elif etype == "tool/result":
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": data["message"]["toolCallId"],
                    "content": _text(data["message"]["content"]),
                }
            )
    return messages, tools


def _parse_atif(traj):
    messages = []
    for step in traj["steps"]:
        source = step["source"]
        if source in ("system", "user"):
            messages.append({"role": source, "content": step["message"]})
        elif source == "agent":
            entry = {"role": "assistant", "content": step.get("message", "")}
            if reasoning := step.get("reasoning_content"):
                entry["reasoning_content"] = reasoning
            if calls := step.get("tool_calls"):
                entry["tool_calls"] = [
                    {
                        "type": "function",
                        "id": c["tool_call_id"],
                        "function": {
                            "name": c["function_name"],
                            "arguments": c["arguments"],
                        },
                    }
                    for c in calls
                ]
            messages.append(entry)
            for res in (step.get("observation") or {}).get("results") or []:
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": res["source_call_id"],
                        "content": res["content"],
                    }
                )
    return messages, None


def load_conversations(trace_dir):
    """Read all ATIF files and session event streams in one dataset directory."""
    conversations = {}
    sessions = defaultdict(list)
    for path in sorted(Path(trace_dir).iterdir()):
        if path.suffix == ".json":
            traj = json.loads(path.read_text(encoding="utf-8"))
            sid = traj["session_id"]
            if sid in conversations:
                raise ValueError(f"Duplicate session ID {sid!r} in {path}")
            conversations[sid] = _parse_atif(traj)
        elif path.suffix == ".jsonl" and path.name != "scores.jsonl":
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    rec = json.loads(line)
                    sessions[rec["sessionId"]].append(rec["event"])
    for sid, events in sessions.items():
        if sid in conversations:
            raise ValueError(f"Duplicate session ID {sid!r} in {trace_dir}")
        conversations[sid] = _parse_session(events)
    if not conversations:
        raise ValueError(f"No trajectories in {trace_dir}")
    return conversations


def build_dataset(trace_dir, model_dir, weights=None, max_length=16384):
    """Encode complete sessions using the checkpoint's own assistant masks."""
    if max_length < 2:
        raise ValueError("Each chunk needs at least one context and one target token")
    conversations = load_conversations(trace_dir)
    if weights is not None and weights.keys() != conversations.keys():
        raise ValueError(
            f"Missing scores for {sorted(conversations.keys() - weights.keys())}, "
            f"missing trajectories for {sorted(weights.keys() - conversations.keys())}"
        )

    tokenizer = AutoTokenizer.from_pretrained(
        model_dir, trust_remote_code=True, local_files_only=True
    )
    encoder_cls = get_class_from_dynamic_module(
        "encoding_qwen4.Qwen4ChatEncoder", model_dir, local_files_only=True
    )
    encoder = encoder_cls(tokenizer)
    examples = []
    for sid, (messages, tools) in conversations.items():
        if not any(m["role"] == "assistant" for m in messages):
            raise ValueError(f"No assistant turns in session {sid!r}")
        if weights is not None and weights[sid] == 0:
            continue
        ids, labels = encoder.render_tokens_and_labels(messages, tools=tools)
        # Causal loss predicts token i from i-1. Carry one context token across
        # each boundary so every assistant target is predicted exactly once.
        for start in range(0, len(ids) - 1, max_length - 1):
            end = start + max_length
            targets = labels[start + 1 : end]
            if any(token != -100 for token in targets):
                chunk = ids[start:end]
                row = {
                    "input_ids": chunk,
                    "attention_mask": [1] * len(chunk),
                    "labels": [-100] + targets,
                }
                if weights is not None:
                    row["advantage"] = weights[sid]
                examples.append(row)
    if not examples:
        raise ValueError(
            f"No trainable targets in {trace_dir}. Check group reward variation."
        )
    return datasets.Dataset.from_list(examples)
