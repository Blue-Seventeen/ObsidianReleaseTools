# templates

This is the production Flask template root used by the platform web layer.

- Top-level `*_page.html` and `*_workspace.html` files are the active templates.
- `backup/` contains archived legacy templates only; files under `backup/` must not be rendered by active routes or used as the source for new work.

New pages should follow the active workspace template pattern and should not depend on `backup/`.
