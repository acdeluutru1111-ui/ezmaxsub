# Task 1 Brief — Add failing runtime-preview contract tests

Read this first; it is the exact requirements for Task 1.

Context: The approved runtime-composited preview will replace the slow FFmpeg preview for supported media. This task is test-only and must establish RED tests before implementation.

Files:
- Modify only `app/check_oneclick_preview_route.py`.
- Do not modify production frontend/backend files.

Add tests that assert:

```python
assert "EzMaxRuntimePreview" in export_effects
assert "preview-oneclick-edit" not in the normal runtime-preview function body
assert "requestVideoFrameCallback" in runtime_preview
assert "previewStartFrame" in runtime_preview
assert "previewEndFrameExclusive" in runtime_preview
```

Add a metadata contract check with expected fields:

```python
assert metadata["frameRate"] > 0
assert metadata["frameCount"] >= 4
assert metadata["isVfr"] in (True, False)
```

Run the existing script with Python 3.12 and confirm it fails because the runtime controller/metadata implementation does not yet exist. Preserve all existing tests. Do not create production code. Write a report to `.superpowers/sdd/runtime-composited-preview/task-1-report.md` containing changed files, command, output, and concerns. Commits are unavailable because this workspace is not recognized as a Git repository.
