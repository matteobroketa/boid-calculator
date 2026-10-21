(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.BoidConfiguration = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const defaults = spec => Object.fromEntries(Object.entries(spec.parameters).map(([name, rule]) => [name, rule.default]));

  // Stored preferences are best-effort; corrupt values must not prevent startup.
  function sanitizeConfig(input, spec) {
    const out = defaults(spec);
    if (!isObject(input)) return out;
    for (const [name, rule] of Object.entries(spec.parameters)) {
      if (!Object.hasOwn(input, name)) continue;
      let value = input[name];
      if (rule.type === 'boolean') value = typeof value === 'boolean' ? value : rule.default;
      else if (rule.type === 'enum') value = rule.options.includes(value) ? value : rule.default;
      else {
        if (typeof value !== 'number' || !Number.isFinite(value)) value = rule.default;
        value = Math.max(rule.minimum, Math.min(rule.maximum, value));
        if (rule.type === 'integer') value = Math.round(value);
      }
      out[name] = value;
    }
    out.separation_radius = Math.min(out.separation_radius, out.perception);
    return out;
  }

  // Imported files are strict and prepared completely before changing live state.
  function parseConfiguration(data, spec) {
    if (!isObject(data)) throw new Error('Configuration must contain a JSON object.');
    const input = Object.hasOwn(data, 'config') ? data.config : data;
    if (!isObject(input)) throw new Error('Configuration settings must be an object.');
    const config = defaults(spec);
    for (const [name, value] of Object.entries(input)) {
      if (!Object.hasOwn(spec.parameters, name)) throw new Error('Unknown configuration key: ' + name);
      const rule = spec.parameters[name];
      if (rule.type === 'boolean') {
        if (typeof value !== 'boolean') throw new Error(name + ' must be boolean.');
      } else if (rule.type === 'enum') {
        if (!rule.options.includes(value)) throw new Error('Invalid option for ' + name + '.');
      } else {
        if (typeof value !== 'number' || !Number.isFinite(value)) throw new Error(name + ' must be finite and numeric.');
        if (rule.type === 'integer' && !Number.isInteger(value)) throw new Error(name + ' must be an integer.');
        if (value < rule.minimum || value > rule.maximum) throw new Error(name + ' is outside its supported range.');
      }
      config[name] = value;
    }
    if (config.separation_radius > config.perception) throw new Error('separation_radius cannot exceed perception.');
    const sourceObstacles = data.obstacles === undefined ? [] : data.obstacles;
    if (!Array.isArray(sourceObstacles)) throw new Error('Obstacles must be a list.');
    const obstacles = sourceObstacles.map((item, index) => {
      if (!isObject(item)) throw new Error('Obstacle ' + (index + 1) + ' must be an object.');
      const radius = item.radius === undefined ? item.r : item.radius;
      if (![item.x, item.y, radius].every(value => typeof value === 'number' && Number.isFinite(value)) || radius <= 0) throw new Error('Obstacle ' + (index + 1) + ' needs finite coordinates and a positive radius.');
      return {x: item.x, y: item.y, r: radius, sprite: null};
    });
    return {config, obstacles};
  }

  return {sanitizeConfig, parseConfiguration};
});
