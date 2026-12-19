---
name: programming-principles
description: Use when implementing, refactoring, or reviewing Bloom workflows for simplicity, ownership, explicit inputs, and failure propagation.
---

# Programming principles

- Keep it simple. A developer new to the repository should see the main steps, edit points and impact at the entrypoint. Avoid one-off wrappers, single-function fragments and implementations hidden in `__init__.py`.
- Target our own servers. Resolve resources from the repository layout and manage dependencies within the repository. Keep fixed endpoints, GPU assignments and runtime settings at their entrypoints. Add configuration, environment variables or CLI options only for variation required by real deployments.
- Allow useful repetition. Independent modules can spell out their own parameters and complete commands. Before sharing logic, identify which rules must change together and what readers can stop tracing.
- Keep only tests that someone actively maintains. For one-off checks, prefer running a real workload. Put any temporary scripts outside the repository and remove them afterward. Do not create a root `tests/` directory for these checks.
- Fail fast. Require explicit paths. Avoid guessing inputs with globs, inventing defaults, silent truncation, fallbacks and partial results. Let clear I/O errors propagate. Avoid redundant prechecks and broad exception handlers.
- Keep plugin names and categories out of the framework and generic CLI. Keep configuration declarative. Where protobuf applies, align TOML with the schema and use generic merging and validation.
- Let real use determine what stays. Remove or redesign obsolete paths without compatibility branches. Follow applicable root `AGENTS.md` instructions. Do not add unsolicited documentation, migration notes, progress reports or agent memory. Treat Chinese versions as authoritative.

## Trace execution

1. Follow an actual workload from arguments through artifact producers and consumers. Verify paths, fields, units and meaning. Remove duplicate validation only after confirming every caller goes through the input boundary.
2. Compare omitted, explicitly empty, conflicting and out-of-range selections. Use a temporary directory to verify cleanup affects only selected targets. Repeated cleanup may succeed on missing artifacts. Conversion must fail on missing input.
3. Queue only execution and tracing fields. Force a task in the middle to fail. Verify the batch stops, later tasks never run, and the original request receives the failure and exit code.
4. Report the location, trigger, observable effect and evidence for behavioral findings. Distinguish static inferences from executed checks.
