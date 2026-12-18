'use strict';

const { readFileSync } = require('node:fs');
const { isIP } = require('node:net');

function validate(config) {
  const hosts = config?.hosts;
  if (!Array.isArray(hosts) || !hosts.length || hosts.length > 32 ||
      new Set(hosts).size !== hosts.length || Object.keys(config).length !== 1) {
    throw new Error('Expected one hosts array with 1–32 unique DNS names');
  }
  for (const host of hosts) {
    if (typeof host !== 'string' || host.length > 253 || isIP(host) ||
        !/\.[a-z][a-z0-9-]*$/.test(host) ||
        host.split('.').some(s => !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(s)) ||
        host.endsWith('.localhost')) {
      throw new Error('Use lowercase ASCII DNS names, without URLs, wildcards, IPs or ports');
    }
  }
  return Object.freeze([...hosts]);
}

function load(file) {
  return validate(JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, '')));
}

module.exports = { load, validate };
