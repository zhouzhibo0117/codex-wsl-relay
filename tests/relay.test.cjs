'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const net = require('node:net');
const tls = require('node:tls');
const { validate } = require('../src/config.cjs');
const { readTarget } = require('../src/hello.cjs');
const { createRelay } = require('../src/relay.cjs');

const names = ['first.example', 'second.example'];
const cat = (...args) => Buffer.concat(args);
const u16 = n => Buffer.from([n >>> 8, n & 255]);
const vector = b => cat(u16(b.length), b);
const record = b => cat(Buffer.from([22, 3, 1]), vector(b));

function hello(host, duplicate = false) {
  const sni = cat(u16(0), vector(vector(cat(Buffer.of(0), vector(Buffer.from(host))))));
  const extensions = vector(cat(u16(43), vector(Buffer.of(2, 3, 4)), sni, duplicate ? sni : Buffer.alloc(0)));
  const body = cat(Buffer.alloc(34), Buffer.of(0), vector(u16(0x1301)), Buffer.of(1, 0), extensions);
  return cat(Buffer.of(1, 0), vector(body));
}

test('configuration accepts exact DNS names only', () => {
  assert.deepEqual(validate({ hosts: names }), names);
  for (const name of ['', 'localhost', '*.example', 'https://site.example', 'a..b', 'a.example:443',
    '127.0.0.1', 'a.localhost', '-a.example', 'a.example\n', 'A.example', 'a.'.repeat(130) + 'org']) {
    assert.throws(() => validate({ hosts: [name] }));
  }
  for (const hosts of [null, [], ['a.example', 'a.example'], 7, Array.from({ length: 33 }, (_, i) => i+'.example')]) {
    assert.throws(() => validate({ hosts }));
  }
  assert.throws(() => validate({ hosts: names, port: 123 }));
});

test('every TCP and TLS split point; case folding; trailing bytes', () => {
  for (const name of names) {
    const body = hello(name.toUpperCase());
    const wire = record(body);
    assert.equal(readTarget(cat(wire, Buffer.of(20, 3, 3, 0, 1, 1)), names), name);
    for (let i = 0; i < wire.length; i++) {
      assert.equal(readTarget(wire.subarray(0, i), names), null);
    }
    for (let i = 1; i < body.length; i++) {
      const split = cat(record(body.subarray(0, i)), record(body.subarray(i)));
      assert.equal(readTarget(split, names), name);
    }
  }
});

test('reject wrong name, duplicate SNI, invalid lengths, non-TLS and oversized hellos', () => {
  for (const host of ['first.example.evil', 'sub.first.example', 'first.example\0', 'first.example.', '']) {
    assert.throws(() => readTarget(record(hello(host)), names));
  }
  for (const body of [record(hello(names[0], true)), Buffer.from('GET / HTTP/1.0'),
    Buffer.of(22, 3, 3, 255, 255), record(Buffer.of(1, 255, 255, 255)), record(Buffer.of(1, 0, 0, 0))]) {
    assert.throws(() => readTarget(body, names));
  }
});

async function listen(t, server) {
  const sockets = new Set();
  server.on('connection', s => sockets.add(s));
  t.after(() => {
    for (const s of sockets) s.destroy();
    server.close();
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  return server.address().port;
}

test('bidirectional relay preserves handshake and coalesced payload', { timeout: 5000 }, async t => {
  const echo = await listen(t, net.createServer(s => s.pipe(s)));
  const calls = [];
  const port = await listen(t, createRelay(names, host => {
    calls.push(host);
    return net.connect(echo, '127.0.0.1');
  }));
  for (const name of names) {
    const client = net.connect(port, '127.0.0.1');
    t.after(() => client.destroy());
    const payload = cat(record(hello(name)), Buffer.from([0, 1, 2, 255]));
    const data = new Promise((resolve, reject) => {
      let received = Buffer.alloc(0);
      client.on('data', chunk => {
        received = cat(received, chunk);
        if (received.length >= payload.length) resolve(received);
      });
      client.on('error', reject);
    });
    client.write(payload.subarray(0, 9));
    client.write(payload.subarray(9));
    const reply = await data;
    assert.deepEqual(reply, payload);
    client.end();
  }
  assert.deepEqual(calls, names);
});

test('real TLS ClientHello reaches only the selected dialer', { timeout: 5000 }, async t => {
  const calls = [];
  const sink = await listen(t, net.createServer(s => s.once('data', () => s.end())));
  const port = await listen(t, createRelay(names, host => {
    calls.push(host);
    return net.connect(sink, '127.0.0.1');
  }));
  for (const servername of [names[1], 'unknown.example', undefined]) {
    const socket = tls.connect({ host: '127.0.0.1', port, servername });
    socket.on('error', () => {}); // Deliberately no server certificate on this sink.
    await new Promise(resolve => socket.once('close', resolve));
  }
  assert.deepEqual(calls, [names[1]]);
});
