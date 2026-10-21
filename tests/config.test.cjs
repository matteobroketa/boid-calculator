const {test} = require('node:test');
const assert = require('node:assert/strict');
const spec = require('../model/model_spec.json');
const {sanitizeConfig, parseConfiguration} = require('../site/assets/config.js');

test('corrupt stored preferences fall back to safe defaults', () => {
  const expected = sanitizeConfig({}, spec);
  for (const invalid of [null, true, 7, 'broken', [], ['count']]) assert.deepEqual(sanitizeConfig(invalid, spec), expected);
  assert.equal(sanitizeConfig({predator: 'false'}, spec).predator, false);
  assert.equal(sanitizeConfig({max_speed: NaN}, spec).max_speed, expected.max_speed);
});

test('presets and browser/Python configuration wrappers round-trip', () => {
  for (const preset of Object.values(spec.presets)) {
    const config = sanitizeConfig(preset, spec);
    const result = parseConfiguration({app: 'boid-calculator', version: 1, config, obstacles: [{x: 10, y: 20, radius: 3}]}, spec);
    assert.deepEqual(result.config, config);
    assert.deepEqual(result.obstacles, [{x: 10, y: 20, r: 3, sprite: null}]);
  }
  assert.deepEqual(parseConfiguration({config: {}, obstacles: [{x: -10, y: 20, r: 4}]}, spec).obstacles, [{x: -10, y: 20, r: 4, sprite: null}]);
  assert.equal(parseConfiguration({seed: 42}, spec).config.seed, 42);
});

test('imports reject invalid configuration instead of silently changing its meaning', () => {
  for (const config of [null, [], 'bad', {unknown: 1}, {predator: 'false'}, {count: 20.5}, {max_speed: NaN}, {max_speed: Infinity}, {boundary: 'invalid'}, {perception: 25, separation_radius: 30}]) {
    assert.throws(() => parseConfiguration({config}, spec));
  }
});

test('all obstacle geometry is validated without mutating the input', () => {
  const valid = {x: 10, y: 20, radius: 3};
  for (const obstacles of [null, {}, [null], [valid, {x: 10, y: 20, radius: -1}], [{x: NaN, y: 20, radius: 3}], [{x: 10, y: Infinity, radius: 3}], [{x: 10, y: 20}], [{x: '10', y: 20, radius: 3}]]) {
    const input = {config: {seed: 42}, obstacles};
    assert.throws(() => parseConfiguration(input, spec));
    assert.deepEqual(input.config, {seed: 42});
    assert.strictEqual(input.obstacles, obstacles);
  }
});
