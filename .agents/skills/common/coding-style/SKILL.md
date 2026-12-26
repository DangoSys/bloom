---
name: coding-style
description: Use when writing or reviewing Bloom code for naming, formatting, file layout, and language conventions.
---

# Coding style

Read neighboring code and the active formatter configuration first. Format only the changes in scope, preserve unrelated edits, and follow upstream conventions in third-party projects. Align English files with their authoritative Chinese `*.zh.md` counterparts. Use English for code comments and program output.

- Follow the Google style guides for C/C++, Python and Shell. Use braces on all C/C++ branches and loops. Let the repository formatter determine layout. Bloom's root `.pre-commit-config.yaml` runs `ruff-format` for Python. Leave tool configuration unchanged for personal preferences.
- Keep paths, prefixes and derived collections in the smallest relevant scope. Place shared rules that must change together in the module that owns their meaning. Keep framework-required module declarations at registration entrypoints.
- Leave Python `__init__.py` empty or export-only. Identify who owns a helper's behavior and inline one-off steps at their call site. Renaming a helper leaves its responsibilities unchanged.
- Keep discovery and registration at assembly entrypoints. Compare actual names, order and interfaces before and after a move. Keep the comparison list out of the framework.
- Follow `.scalafmt.conf` for Scala. Name Chisel interfaces by role and avoid `xxxPort`, LazyModule and needless `private`. Put annotations such as `@public` on the preceding line with matching indentation.
- Use rustfmt. Limit `lib.rs` and `mod.rs` to module declarations and re-exports. Keep types, functions, implementations and registration in named files.
- For CMake, write only `CMakeLists.txt`; do not add standalone `*.cmake` files (including generated `*.cmake` files for `include`), so build logic stays cohesive and maintainable.
- Name responsibilities and units precisely. Distinguish bytes, elements, tokens, cycles and elapsed time. Explain constraints and reasons in comments. When explicitly asked for documentation, teach the boundaries, approach and first steps.

In reviews, cite the location and rule. Separate naming, file organization and formatting from behavioral findings. Preserve behavior in style-only edits.
