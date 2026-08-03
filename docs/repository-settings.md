# Recommended repository settings

These settings cannot be represented entirely by committed files.

## About section

Description:

> Deterministic boid movement visualizer and pure-Python trajectory calculator with shared parameters, presets, boundaries, metrics, and exports.

Website:

`https://matteobroketa.github.io/boid-calculator/`

Topics:

`boids`, `flocking`, `collective-motion`, `agent-based-model`, `simulation`, `trajectory`, `python`, `github-pages`, `scientific-computing`, `visualization`

## GitHub Pages

Under **Settings → Pages**, select **GitHub Actions** as the publishing source. The committed Pages workflow deploys `site/` after pushes to `main` that affect the site or model specification.

## Branch protection

For `main`, recommended rules are:

- Require a pull request before merging when multiple contributors are active.
- Require the `CI / package-and-site` check and all supported Python checks.
- Require branches to be up to date before merging.
- Block force pushes and branch deletion.
- Allow repository administrators to bypass during initial setup only if necessary.

## Security and releases

- Enable private vulnerability reporting.
- Keep Dependabot alerts and security updates enabled.
- Create a protected `pypi` environment before enabling trusted publishing.
- Keep workflow permissions at read-only by default; individual workflows request only required write permissions.
