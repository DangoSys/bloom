"""Use the image's Bloom DSH profile with Harbor's headless runner and ATIF exporter."""

from harbor.agents.installed.deepseek_harness import DeepSeekHarness
from harbor.environments.base import BaseEnvironment


class DshAgent(DeepSeekHarness):
    """Run Bloom's preinstalled DSH without replacing it through npm."""

    @staticmethod
    def name() -> str:
        return "bloom-dsh"

    async def install(self, environment: BaseEnvironment) -> None:
        await self.exec_as_agent(
            environment,
            command='test "$(readlink -f "$(command -v dsh)")" = /opt/bloom/harness/dsh',
        )

    @property
    def extra_env(self) -> dict[str, str]:
        return {
            **super().extra_env,
            "BLOOM_TRACE_DIR": str(self.environment_logs_dir / "traces"),
        }
