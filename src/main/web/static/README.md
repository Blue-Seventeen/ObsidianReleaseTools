# static

This is the production static asset root used by the platform Flask app.

- `css/`, `js/`, and `shared/` contain active platform frontend assets.
- `backup/` contains archived legacy UI assets only; files under `backup/` must not be imported by active templates or new code.

New frontend work should go into the active folders, not `backup/`.
