# Owner checklist before making this repository public

The release is being prepared in the existing `praxis924` repository. Keep it private until the remaining GitHub-side cleanup and checks below are complete.

## Completed in the sanitized release

- `main` now points to a single-root sanitized history (`bc6665a`). Old remote branches and tags were removed. A verified backup bundle is stored outside the repository locally; do not push old branches or tags back to GitHub.
- Curriculum, exercises, seed data, screenshots, icons, illustrations, and private operations files are excluded pending rights review. See [RIGHTS_STATUS.md](RIGHTS_STATUS.md).
- Dependency license metadata is inventoried in [DEPENDENCY_LICENSE_REVIEW.md](DEPENDENCY_LICENSE_REVIEW.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Before distributing any container or bundle, inspect the built artifact and include its matching full license texts/attributions.
- MIT covers first-party code and lets both the owner and others offer paid services using it. Contributions are offered under MIT; changing the project license later may require contributors' permission.
- The retained CI workflow uses read-only `contents` permission and has no deployment steps. Repository Actions default token permissions were checked as read-only. No secret values were read.
- A ruleset for `main` was created: pull requests, one approval, conversation resolution, and no force-pushes or branch deletion. GitHub indicated it is not enforced on this private repository under the current plan, but will apply if the repository becomes public.

## Remaining GitHub-side cleanup

- **170 old deployment records remain** and refer to pre-cleanup commits and pull requests. Delete the records before changing visibility. GitHub provides a delete-deployment API; the current connected GitHub tools do not expose it. No deployment records have been deleted.
- **54 old pull requests remain** (53 merged, 1 closed unmerged). Old pull-request refs and cached diffs can survive a history rewrite. GitHub Support can dereference or remove affected PR references and cached views when it determines sensitive data warrants removal. Its documented process requires the affected PR count and first changed commit(s); this repository's history rewrite did not produce a `git-filter-repo` first-changed-commit report. Do not claim a purge until Support confirms it.
- Review and remove old Actions workflow runs/logs/artifacts that reference the old history. GitHub documents deletion in the Actions UI/API; these were not purged or fully audited.
- Two associated packages (`praxis924-backend` and `praxis924-frontend`) were observed as private. Keep them private unless their contents receive a separate release review.
- Repository Actions secrets include deployment and API key names. Their values were not inspected, and the clean workflow does not reference them. Confirm they are no longer needed, then remove obsolete secrets before public release; rotate any credential found in old history or logs.
- Production environment branch restriction was set to `main`; no reviewers or environment secrets were visible. Recheck the environment controls before any future production workflow is introduced.
- After a CI run reports the exact job check names, add the backend and frontend checks as required status checks in branch protection/ruleset. Do not guess names. CI was not manually run as part of this preparation.

## Before the visibility change

- Check `RIGHTS_STATUS.md` and clear rights for any curriculum or media intended for release.
- Complete the GitHub-side cleanup and security review above, and verify no production secrets or private data remain in GitHub PR records, deployment records, Actions logs/artifacts, releases, packages, or other refs.
- Tell collaborators to discard old clones or carefully rebase them so old commits are not pushed back to `main`.
- Change repository visibility only after the owner has reviewed this checklist and explicitly decided to make the existing repository public.

If the product later adds hosting or paid services, keep deployment credentials in protected environments and require approval for production deployments from reviewed `main` commits.
