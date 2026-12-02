# Owner checklist before making this repository public

The release changes are being prepared for the existing `praxis924` repository. Its GitHub
visibility must remain private until every item below is complete.

## Source and rights

- Use the clean release history only. The pre-release history is backed up locally; do not push
  its branches or tags. Existing collaborators must discard old clones or carefully clean them
  before contributing, so old commits are not reintroduced.
- Curriculum, exercises, seed data, screenshots, icons, illustrations, and private operations
  files are excluded pending rights review. See [RIGHTS_STATUS.md](RIGHTS_STATUS.md).
- Dependency license metadata is inventoried in [DEPENDENCY_LICENSE_REVIEW.md](DEPENDENCY_LICENSE_REVIEW.md)
  and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Before distributing any container or
  bundle, inspect the built artifact and include the matching full license texts/attributions.
- MIT lets the owner and other people sell services using this code. Contributions are licensed
  under MIT; changing the project license later may require contributors' permission.

## GitHub history cleanup

- Remove all old remote branches and tags so they cannot expose the pre-release commits.
- GitHub reports 54 closed pull requests, including PRs with curriculum/media changes. After
  rewriting history, contact GitHub Support to remove cached views and internal pull request refs.
  Do not make this repository public until Support confirms the purge.

## GitHub security settings

- Protect `main`: require pull requests, review before merge, and passing `Backend checks` and
  `Frontend checks`; block force pushes and branch deletion after cleanup is complete.
- In **Settings > Actions > General**, set the default `GITHUB_TOKEN` permission to read-only and
  verify it. The included CI workflow requests only `contents: read` and no secrets.
- Confirm there are no production secrets or production environment in this repository. This
  release baseline contains no deployment workflow or deploy credentials.
- If deployment is reintroduced later, use a separate private production workflow, require
  production environment reviewer approval, and restrict deployment to reviewed `main` commits.

Do not change visibility until the repository owner confirms these checks, third-party artifact
notices are ready for any planned distribution, and GitHub Support confirms pull request cleanup.
