# Working with Git

Use a separate commit for each completed step. Keep related fixes in follow-up commits so the original version remains available. Include the step number and a short description in the subject. The commit body records why the change matters, which checks ran and what remains open.

## One-time Windows setup

Use an existing clone if you have one. Otherwise, run this from PowerShell with Git installed. The command creates a new CareOPS360 subfolder, leaving previously extracted files in the parent folder alone.

```powershell
git clone https://github.com/GirishGowdaG/CareOPS360.git "D:\class\Project\CareOps_360\CareOPS360"
Set-Location -LiteralPath "D:\class\Project\CareOps_360\CareOPS360"
git status --short --branch
```

## See when changes happened

```powershell
git fetch origin --tags
git log origin/main --date=iso-strict --format="%h %ad %s"
git log --follow -- README.md
git show --stat HEAD
git tag --list "step-*" --sort=creatordate
```

A commit records author and committer times. The time GitHub received a push can differ. To see the exact files in a past version, open a commit on GitHub and select **Browse files**.

## Compare and recover

Compare the Step 0 review with the published v0.2 draft and open the older copy for reference.

```powershell
git show step-00-v0.2.1:README.md
git log --oneline step-00-v0.2..step-00-v0.2.1
git diff step-00-v0.2 step-00-v0.2.1 -- CareOps360_H01_demo.html tests/
git diff step-00-v0.2:docs/CareOps360_CO-001_Requirements_v0.2.md step-00-v0.2.1:docs/CareOps360_CO-001_Requirements_v0.2.1.md
git worktree add --detach ../CareOPS360-review step-00-v0.2
```

The last command opens the old version in a separate directory. Pick an unused directory name. You can compare the two folders without changing your current files.

To recover one file, start with a clean working tree. Save any local edits first. On a new branch, restore the desired version, inspect the diff and commit it only if it is correct.

```powershell
git status --short
git switch -c restore/readme
git restore --source=step-00-v0.2.1 -- README.md
git diff -- README.md
git add -- README.md
git commit -m "Restore README from Step 0 v0.2.1"
git push -u origin restore/readme
```

Open a pull request for that branch to apply it to main. To undo an entire ordinary commit instead, run `git revert <commit-id>` on a clean branch, replacing the placeholder with a hash from the log. This creates a new commit and preserves both versions.
