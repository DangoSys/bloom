import { spawn } from "node:child_process";
import { createInterface } from "node:readline";

export const name = "bloom-model-tunnel";

/** Keep the model's SSH port forward alive for the lifetime of the profile. */
export async function apply(ctx) {
  const ssh = spawn(
    "ssh",
    [
      "-N",
      "-o",
      "BatchMode=yes",
      "-o",
      "GSSAPIAuthentication=no",
      "-o",
      "ControlPath=none",
      "-o",
      "ExitOnForwardFailure=yes",
      "-o",
      "ConnectTimeout=10",
      "-o",
      "ServerAliveInterval=30",
      "-o",
      "PermitLocalCommand=yes",
      "-o",
      "LocalCommand=echo bloom-tunnel-ready",
      "-L",
      "127.0.0.1:8000:127.0.0.1:8000",
      "wanghui@192.168.97.15",
    ],
    { stdio: ["ignore", "pipe", "inherit"] },
  );

  let disposed = false;
  ctx.effect(
    () => () => {
      disposed = true;
      ssh.kill();
    },
    "bloom-model-tunnel.ssh",
  );

  const output = createInterface({ input: ssh.stdout });
  try {
    await new Promise((resolve, reject) => {
      const timeout = setTimeout(
        () =>
          reject(new Error("Bloom SSH tunnel did not start within 15 seconds")),
        15_000,
      );
      const succeed = () => {
        clearTimeout(timeout);
        resolve();
      };
      output.on("line", (line) => {
        if (line === "bloom-tunnel-ready") succeed();
      });
      ssh.once("error", (error) => {
        clearTimeout(timeout);
        reject(error);
      });
      ssh.once("exit", (code, signal) => {
        clearTimeout(timeout);
        const message = `Bloom SSH tunnel exited (${signal ?? code})`;
        reject(new Error(message));
        if (!disposed) console.error(message);
      });
    });
  } catch (error) {
    disposed = true;
    ssh.kill();
    throw error;
  } finally {
    output.close();
  }
}
