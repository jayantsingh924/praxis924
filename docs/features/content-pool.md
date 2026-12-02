# Content import and export

Praxis924 includes code for importing and exporting lesson data. The content format and pipeline
are implemented in `backend/app/services/pool_service.py` and the related scripts under
`backend/app/scripts/`.

This release baseline intentionally does not include any curriculum, exercise bank, or pool data.
Its source and reuse rights are pending review. The root [rights status](../../RIGHTS_STATUS.md)
explains the exclusion. Do not add or publish content through this repository until a maintainer
has documented its source and license.

The API and admin UI still expose content-management features, but a new local instance starts
without lessons. Operators must provide their own rights-cleared data before using learner
workflows.

