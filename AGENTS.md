# CareOps 360 project workflow

- Work in the existing checkout under `D:\class\Project\CareOps_360`. Import bundles only after verifying them and confirming a fast-forward with `git merge --ff-only`. Never overwrite unrelated changes.
- For every completed step, update local files, run relevant tests, update CHANGELOG.md, commit, push and verify on GitHub. Keep these instructions in AGENTS.md. Use the existing Windows GitHub authentication for authorised pushes.
- After each completed project step, update CHANGELOG.md with the date, step ID, changes, verification and outstanding work. Record actual dates. Keep proposed work separate from completed work.
- Check the branch, remote and pending edits before committing. Preserve unrelated changes. Stage only the intended project files, review the staged diff and run the relevant checks. Never commit secrets, real patient records, private local paths in logs or database exports.
- Use a descriptive commit such as "Step 01 (CO-003) - Record environment checks". Include tests and their results in the body. For a completed milestone, create an annotated tag such as step-01-v0.2. Keep prior tags intact.
- Push the step commit and its new tag to the intended branch of https://github.com/GirishGowdaG/CareOPS360.git when authorised. Respect branch protections and use a review branch if needed. Never force-push or rewrite shared history.
- Verify the remote commit and tag before reporting success. If a push is blocked, keep the local commits, report the exact blocker and provide a Git bundle so the work can be transferred.
