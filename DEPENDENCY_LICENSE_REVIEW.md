# Third-party dependency license review

**Reviewed:** 2026-12-02  
**Scope:** exact dependency locks in `frontend/package-lock.json` and `backend/uv.lock`.

The package-by-package attribution ledger is in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). It lists all 712 npm lock entries and the 95
Python distributions present in the environment synchronized from the Python lock. It is an
inventory, not the full license-text bundle for a built artifact.

This is a license inventory for the sanitized source snapshot, not legal advice. The root MIT
license applies to Praxis924 first-party code and documentation only. It does not relicense
third-party packages.

## Inventory

- npm lock: 712 package entries. Most are MIT, ISC, Apache-2.0, or BSD. The lock has two packages
  with no SPDX license field; their published tarballs were checked separately (see below).
- Python lock: 96 package records. A `uv sync --locked --all-groups` resolved 95 installed package
  distributions; their installed metadata and bundled license files were inspected.
- No dependency declared GPL or AGPL in the inspected metadata. LGPL, MPL, and Creative Commons
  licenses are present and need their own notices and terms where the corresponding material is
  redistributed.

## Packages needing explicit notice or distribution review

| Package(s) | Locked license | Finding and handling |
| --- | --- | --- |
| `psycopg`, `psycopg-binary` 3.3.4 | LGPL-3.0-only | Backend runtime dependencies. The backend Dockerfile copies the installed virtual environment into its runtime image. Preserve both package license files and review LGPL source/relinking obligations before distributing that image. |
| `@img/sharp-libvips-*` 1.2.4 | LGPL-3.0-or-later | Optional platform packages pulled through `sharp` 0.34.5. The frontend Dockerfile uses Alpine; the lock includes the `linuxmusl` packages. Confirm whether Next's standalone runtime contains them, and include applicable notices if it does. |
| `certifi` 2026.5.20; `pywebpush` 2.3.0; `py-vapid` 1.9.4 | MPL-2.0 | Python runtime dependencies. Keep their license notices; if modifying MPL-covered files, review the file-level source-disclosure terms. |
| `orjson` 3.11.9 | MPL-2.0 AND (Apache-2.0 OR MIT) | Python runtime dependency. Retain the MPL and selected permissive license notices shipped with the package. |
| `caniuse-lite` 1.0.30001799 | CC-BY-4.0 | Transitive npm dependency. Check whether its browser-support data is present in any distributed frontend image or bundle; provide attribution for redistributed data. |
| `axe-core` 4.12.1 | MPL-2.0 | Development-only dependency in the locked graph. Keep its notice in developer dependency distributions. |
| `dompurify` 3.4.11 | MPL-2.0 OR Apache-2.0 | The package offers an Apache-2.0 alternative. Preserve the package notice and the license choice in any redistributed bundle. |
| `python-dateutil` 2.9.0.post0 | Dual License | The installed distribution includes a license file describing Apache-2.0 and earlier BSD-licensed contributions. Keep the bundled license and contributor notices. |

## Lock entries without an SPDX field

- `format` 0.2.2 has no license value in the npm lock or registry metadata. Its published package
  README has a License section linking to MIT; retain that MIT notice if it is redistributed.
- `khroma` 2.1.0 has no license value in the npm lock or registry metadata. Its published package
  tarball includes an MIT license file.
- `rgbcolor` 1.0.1 declares `MIT OR SEE LICENSE IN FEEL-FREE.md`; its tarball also contains an MIT
  `LICENSE.md`, so the MIT option is available. Preserve that notice.

## Release handling

The public snapshot has no workflow that publishes container images. This repository can still be
built into containers using its Dockerfiles. Before distributing a container, binary bundle, or
other artifact, generate and include the exact third-party license texts and attributions for the
packages actually present in that artifact. In particular, verify the LGPL `psycopg` and libvips
components and the CC-BY browser-support data in the final images.

These dependency terms do not prevent the project owner from offering paid hosted services. They
remain separate from Praxis924's MIT terms and apply according to what third-party components are
actually redistributed.

## Package metadata references

- PyPI: [psycopg-binary 3.3.4](https://pypi.org/project/psycopg-binary/3.3.4/),
  [pywebpush 2.3.0](https://pypi.org/project/pywebpush/2.3.0/), and
  [py-vapid 1.9.4](https://pypi.org/project/py-vapid/1.9.4/).
- npm: [sharp platform installation](https://sharp.pixelplumbing.com/install/),
  [caniuse-lite](https://www.npmjs.com/package/caniuse-lite/v/1.0.30001799),
  [format 0.2.2](https://www.npmjs.com/package/format/v/0.2.2),
  [khroma 2.1.0](https://www.npmjs.com/package/khroma/v/2.1.0), and
  [rgbcolor 1.0.1](https://www.npmjs.com/package/rgbcolor/v/1.0.1).

