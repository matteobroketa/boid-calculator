# Release guide

## Before tagging

1. Update the version in `pyproject.toml`, `src/boid_calculator/__init__.py`, and `model/model_spec.json`.
2. Update `CHANGELOG.md` and `CITATION.cff`.
3. Regenerate shared model files with `python scripts/sync_model.py`.
4. Run `make check` and `make build`.
5. Confirm the GitHub Pages application works from `site/` and the generated standalone HTML works locally.

## Create a release

```bash
git tag v1.0.0
git push origin v1.0.0
```

The release workflow validates the tag against all version declarations, tests the package and browser assets, builds the wheel, source distribution, standalone HTML, and checksums, generates provenance attestations, and creates the GitHub Release.

## PyPI publishing

PyPI publication is intentionally disabled until trusted publishing is configured. Register `matteobroketa/boid-calculator`, workflow `release.yml`, and environment `pypi` as a trusted publisher. Create the GitHub environment `pypi`, then set repository variable `PYPI_PUBLISH=true`.

Do not add a long-lived PyPI API token to repository secrets.

## Failed release

Do not move or reuse a published tag. Delete an unpublished failed tag, correct the source, create a new commit, and recreate the tag. For an already published release, increment the package version and issue a new release.
