---
name: trajectory-data
description: Inspect or change Bloom ATIF and session JSONL parsing, score joins, tool associations, assistant masks and long-trajectory chunking.
---

# Trajectories and training examples

Trace one session from raw events to training labels. Select an explicit dataset directory and read its immediate files. Process nested batches separately.

- ATIF uses `session_id` as the session key. Map `agent` to `assistant` and preserve reasoning content. Match each tool call's `tool_call_id` to the observation's `source_call_id`. Check two tools returning out of order.
- Group JSONL events by `sessionId` and order them by `seq`. Parse JSON string arguments and preserve call `id` and result `toolCallId`. Read the file line by line to avoid splitting records at Unicode separators inside text.
- Read `scores.jsonl` separately. Online data requires one score per session and finite numeric rewards in `[0, 1]`. Reject duplicates, missing and extra records. Keep groups for the same task in different sampling rounds separate.
- Use the local Qwen4 encoder for tokens and labels. Verify masking of user messages, tool results and template prefills. Overlap chunks by one context token and mask the first label. Concatenate all valid targets in order and compare token by token with the original unchunked targets.

Inspect the encoding stage of `$sft` or `$grpo` on the real inputs. Distinguish session, chunk and loss-bearing token counts.
