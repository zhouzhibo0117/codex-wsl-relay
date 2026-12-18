'use strict';

const net = require('node:net');
const { readTarget } = require('./hello.cjs');
const { validate } = require('./config.cjs');

const connect = host => net.connect({ host, port: 443, allowHalfOpen: true });

// The dial function is injectable for offline tests. Only validated entries
// from the operator's allowlist can reach it.
function createRelay(hosts, dial = connect) {
  const targets = validate({ hosts });
  const server = net.createServer({ allowHalfOpen: true }, client => {
    let upstream;
    let pending = Buffer.alloc(0);
    let deadline = setTimeout(close, 10_000);

    function close() {
      clearTimeout(deadline);
      client.destroy();
      upstream?.destroy();
    }

    function onHello(chunk) {
      const wire = pending.length ? Buffer.concat([pending, chunk]) : chunk;
      let host;
      try {
        host = readTarget(wire, targets);
      } catch {
        close();
        return;
      }
      if (!host) {
        pending = wire;
        return;
      }
      pending = null;
      client.pause();
      client.removeListener('data', onHello);
      clearTimeout(deadline);
      deadline = setTimeout(close, 15_000);
      upstream = dial(host);
      upstream.on('error', close).once('close', close);
      upstream.once('connect', () => {
        clearTimeout(deadline);
        for (const socket of [client, upstream]) {
          socket.setKeepAlive(true, 30_000);
          socket.setTimeout(900_000, close);
        }
        upstream.pipe(client);
        // This also forwards any data coalesced after the ClientHello.
        upstream.write(wire);
        client.pipe(upstream);
      });
    }

    client.on('error', close).once('close', close);
    client.once('end', () => { if (!upstream) close(); });
    client.on('data', onHello);
  });
  server.maxConnections = 256;
  return server;
}

module.exports = { createRelay };
