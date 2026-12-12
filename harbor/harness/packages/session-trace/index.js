import { appendFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

export const name = "bloom-session-trace";
export const inject = ["sessions"];

/** Export committed session events locally as timestamped JSONL files. */
export function apply(ctx, config = {}) {
  const directory =
    process.env.BLOOM_TRACE_DIR ||
    config.traceDir ||
    join(process.env.DSH_HOME, "traces");
  mkdirSync(directory, { recursive: true, mode: 0o700 });

  const timestamp = () => {
    const d = new Date();
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
  };

  const paths = new Map();
  const tracePath = (sessionId) => {
    let file = paths.get(sessionId);
    if (!file) {
      const safeId = sessionId.replace(/[^a-zA-Z0-9._-]/g, "_");
      file = join(directory, `${timestamp()}-${safeId}.jsonl`);
      paths.set(sessionId, file);
    }
    return file;
  };

  ctx.on("session/event", (session, event) => {
    const record = JSON.stringify({ sessionId: session.id, event }) + "\n";
    appendFileSync(tracePath(session.id), record, { mode: 0o600 });
  });
}
