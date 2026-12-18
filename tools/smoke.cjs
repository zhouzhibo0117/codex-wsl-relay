'use strict';

// Integration test: a short-lived loopback port, no hosts or registry edits.
const path = require('node:path');
const fs = require('node:fs');
const { spawn } = require('node:child_process');
const { load } = require('../src/config.cjs');
const { createRelay } = require('../src/relay.cjs');

const distro = process.argv[2];
if (!distro || distro.startsWith('-')) throw new Error('Pass the WSL distribution name');
const hosts = load(path.join(__dirname, '../config.example.json'));
const server = createRelay(hosts);
server.listen(0, '127.0.0.1', () => {
  const args = ['-d', distro, '--exec', '/usr/bin/python3', '-I', '-B', '-',
    hosts.join(','), String(server.address().port)];
  const child = spawn('wsl.exe', args, { windowsHide: true, stdio: ['pipe', 'inherit', 'inherit'] });
  const timeout = setTimeout(() => {
    child.kill();
    process.exit(1);
  }, 35000);
  child.stdin.on('error', () => {}); // An unavailable distro may close stdin early.
  child.stdin.end(fs.readFileSync(path.join(__dirname, '../linux/check.py')));
  child.on('exit', code => {
    process.exitCode = code ?? 1;
    server.close(() => clearTimeout(timeout));
  });
});
