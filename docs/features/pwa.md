# Progressive web app behavior

The frontend registers a service worker for an offline fallback and queued practice-attempt
replay. The service worker deliberately does not cache authenticated API responses, uploads, or
AI tutor streams.

This release baseline excludes the original icons, splash screens, and Lucy artwork pending a
rights review. The app manifest therefore has no branded icons and the Lucy components render a
text placeholder. Install appearance and push-notification icons should be restored only with
new, rights-cleared assets; see [RIGHTS_STATUS.md](../../RIGHTS_STATUS.md).

