# Repository Instructions

## ChangeLog maintenance

- When implementing an authorized, user-facing change in this repository, update `ChangeLog.md` in the same task with a polished, copy-ready entry under the current `Unreleased` target version. Do not wait for a Git commit or push.
- Skip discussion-only work and any changes the user explicitly asks to leave out of the changelog.
- Curate entries for user-visible behavior and benefits. Do not generate a commit-by-commit history or include unsupported claims.
- Keep entries self-contained so the user can copy one or several entries into GitHub release notes independently.
- After a release, keep the entries included in that release under its dated version heading, then add a new `Unreleased` section targeting the next version.
- Before editing the changelog, read its current contents and follow its existing organization and style. Do not guess a version target; use the current target recorded there unless the user specifies otherwise.
