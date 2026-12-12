"""Harbor BaseInstalledAgent wrapper registering DeepSeek Harness (dsh)."""

from __future__ import annotations

import json
import shlex
import tempfile
import uuid
from pathlib import Path
from typing import override

import yaml

from harbor.agents.capabilities import AgentCapabilities
from harbor.agents.installed.base import BaseInstalledAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext


class DshAgent(BaseInstalledAgent):
    """Run DeepSeek Harness (`dsh`) inside a Harbor sandbox against local vLLM."""

    capabilities = AgentCapabilities(base_url=True)

    @staticmethod
    @override
    def name() -> str:
        return "dsh"

    @override
    async def install(self, environment: BaseEnvironment) -> None:
        pass

    def _model_id(self) -> str:
        name = self.model_name or "Qwen4-35B-A3B-SFT"
        return name.split("/", 1)[1] if "/" in name else name

    def _render_patch_yaml(self) -> str:
        config_path = Path(__file__).resolve().parent / "harness/config.yml"
        entries = yaml.safe_load(config_path.read_text())
        model_id = self._model_id()
        base_url = self._base_url or "http://172.17.0.1:8000/v1"
        for entry in entries:
            if entry["id"] == "agent-default-model":
                entry["config"]["model"] = model_id
            elif entry["id"] == "llm-pi-ai":
                bloom = entry["config"]["providers"]["bloom"]
                bloom["baseURL"] = base_url
                if model_id not in {m["id"] for m in bloom["models"]}:
                    bloom["models"].append(
                        {
                            "id": model_id,
                            "contextWindow": 131072,
                            "maxTokens": 8192,
                            "input": ["text"],
                        }
                    )
        return yaml.safe_dump(entries, sort_keys=False)

    async def _upload_text(
        self, environment: BaseEnvironment, content: str, remote_path: str
    ) -> None:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as f:
            f.write(content)
            local = Path(f.name)
        try:
            await environment.upload_file(local, remote_path)
        finally:
            local.unlink()

    @override
    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        run_id = uuid.uuid4().hex[:12]
        patch_path = f"/tmp/dsh-patch-{run_id}.yml"
        prompt_path = f"/tmp/dsh-instruction-{run_id}.txt"
        traces_dir = (self.environment_logs_dir / "traces").as_posix()
        output_log = (self.environment_logs_dir / "dsh.txt").as_posix()

        await self._upload_text(environment, self._render_patch_yaml(), patch_path)
        await self._upload_text(environment, instruction, prompt_path)

        env = {"BLOOM_TRACE_DIR": traces_dir}
        inner = (
            f"mkdir -p {shlex.quote(traces_dir)} && "
            f"dsh --profile headless --patch {shlex.quote(patch_path)} "
            f"--permission-mode danger-full-access --approval-policy never "
            f"- < {shlex.quote(prompt_path)} "
            f"2>&1 | tee {shlex.quote(output_log)}"
        )
        try:
            await self.exec_as_agent(
                environment,
                command=f"bash -o pipefail -c {shlex.quote(inner)}",
                env=env,
            )
        finally:
            self._populate_usage(context)

    def _populate_usage(self, context: AgentContext) -> None:
        traces_dir = self.logs_dir / "traces"
        in_tok = out_tok = cache_tok = 0
        for path in sorted(traces_dir.glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                ev = json.loads(line)["event"]
                data = ev.get("data", {})
                usage = data.get("usage") or data.get("message", {}).get("usage")
                if usage:
                    in_tok += int(usage.get("input", 0))
                    out_tok += int(usage.get("output", 0))
                    cache_tok += int(usage.get("cacheRead", 0))
        context.n_input_tokens = in_tok
        context.n_output_tokens = out_tok
        context.n_cache_tokens = cache_tok
