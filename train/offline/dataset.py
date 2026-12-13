"""Parse Harbor ATIF JSON trajectories and legacy session JSONL logs into assistant-only examples."""

from collections import defaultdict
import json
from pathlib import Path

from datasets import Dataset


def _text(blocks):
    return "".join(b["text"] for b in blocks if b.get("type") == "text")


def _parse_args(raw):
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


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
                    "function": {
                        "name": b["name"],
                        "arguments": _parse_args(b.get("arguments", "{}")),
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
                    "content": _text((data.get("message") or {}).get("content") or []),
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
                        "function": {
                            "name": c["function_name"],
                            "arguments": c["arguments"],
                        },
                    }
                    for c in calls
                ]
            messages.append(entry)
            for res in (step.get("observation") or {}).get("results") or []:
                messages.append({"role": "tool", "content": str(res["content"])})
    return messages, None


def _load_conversations(trace_dir):
    root = Path(trace_dir)
    conversations = {}
    for f in sorted(root.glob("*.json")):
        traj = json.loads(f.read_text(encoding="utf-8"))
        conversations[traj["session_id"]] = _parse_atif(traj)
    sessions = defaultdict(list)
    for f in sorted(root.glob("*.jsonl")):
        if f.name == "scores.jsonl":
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                sessions[rec["sessionId"]].append(rec["event"])
    for sid, events in sessions.items():
        conversations[sid] = _parse_session(events)
    return conversations


def _mask_assistant_only(input_ids, tokenizer):
    im_start, im_end = (
        tokenizer.convert_tokens_to_ids("<|im_start|>"),
        tokenizer.convert_tokens_to_ids("<|im_end|>"),
    )
    header = [im_start] + tokenizer.encode("assistant", add_special_tokens=False)
    nl = tokenizer.encode("\n", add_special_tokens=False)
    hlen, nlen, n = len(header), len(nl), len(input_ids)
    labels, i = [-100] * n, 0
    while i <= n - hlen:
        if input_ids[i : i + hlen] == header:
            i += hlen + (nlen if input_ids[i + hlen : i + hlen + nlen] == nl else 0)
            while i < n:
                labels[i] = input_ids[i]
                i += 1
                if labels[i - 1] == im_end:
                    break
        else:
            i += 1
    return labels


def build_dataset(trace_path, tokenizer, max_length=16384, weights=None):
    examples = []
    for sid, (messages, tools) in _load_conversations(trace_path).items():
        if weights is not None and abs(weights.get(sid, 0.0)) < 1e-6:
            continue
        if not any(m["role"] == "assistant" for m in messages):
            continue
        ids = tokenizer.apply_chat_template(
            messages, tools=tools, tokenize=True, add_generation_prompt=False
        )
        ids = ids if isinstance(ids, list) else ids["input_ids"]
        labels = _mask_assistant_only(ids, tokenizer)
        for s in range(0, len(ids), max_length):
            c_ids, c_lbl = ids[s : s + max_length], labels[s : s + max_length]
            if any(t != -100 for t in c_lbl):
                row = {
                    "input_ids": c_ids,
                    "attention_mask": [1] * len(c_ids),
                    "labels": c_lbl,
                }
                if weights is not None:
                    row["advantage"] = float(weights[sid])
                examples.append(row)
    if not examples:
        raise ValueError(f"No trainable assistant turns found in {trace_path}")
    return Dataset.from_list(examples)
