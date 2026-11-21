import { appendFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

export const name = "bloom-session-trace";
export const inject = ["sessions"];

/** Export committed session events as JSON Lines for training. */
export function apply(ctx) {
  const directory = join(process.env.DSH_HOME, "traces");
  mkdirSync(directory, { recursive: true, mode: 0o700 });
  const path = join(directory, "sessions.jsonl");
  ctx.on("session/event", (session, event) => {
    const record = JSON.stringify({ sessionId: session.id, event });
    appendFileSync(path, record + "\n", { mode: 0o600 });
  });
}
