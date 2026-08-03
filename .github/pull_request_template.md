## Summary

Describe the change and the problem it solves.

## Validation

- [ ] `python scripts/sync_model.py --check`
- [ ] `python -m pytest`
- [ ] `ruff check .`
- [ ] `node --check site/assets/model.js`
- [ ] `node --check site/assets/app.js`
- [ ] Browser behavior checked when site files changed

## Model parity

- [ ] No trajectory-affecting behavior changed.
- [ ] Browser and Python implementations were updated together.
- [ ] Shared parameter metadata and presets were regenerated.
- [ ] Tests cover deterministic and boundary behavior.

Select every statement that applies and explain any unchecked item.
