# Controlled Publication Workflow

This repository uses a fail-closed workflow.

1. Research and source material remain in Notion and private Google Drive folders.
2. A report is rewritten or exported into an approved public draft.
3. The draft is reviewed for licensing, privacy, attribution, and completeness.
4. The file is added to `sync/manifest.json` with `approved: true`.
5. `scripts/validate_public_content.py` must pass.
6. Only then may the file be committed and deployed.

There is intentionally no unrestricted Notion-to-GitHub or Drive-to-GitHub mirror. Automated copying would create an unacceptable risk of publishing licensed research or private source files.
