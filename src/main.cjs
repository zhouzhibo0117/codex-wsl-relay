'use strict';

const { load } = require('./config.cjs');
const { createRelay } = require('./relay.cjs');

function main([file, option, ...rest]) {
  if (!file || (option && option !== '--hosts') || rest.length) {
    throw new Error('Usage: node src/main.cjs CONFIG [--hosts]');
  }
  const hosts = load(file);
  if (option === '--hosts') {
    console.log(hosts.join(','));
    return;
  }
  const server = createRelay(hosts);
  server.on('error', err => {
    console.error('Relay listener failed:', err.code);
    process.exitCode = 1;
  });
  server.listen(443, '127.0.0.1', () => {
    console.log('Listening on 127.0.0.1:443 for %d host(s)', hosts.length);
  });
  function stop() {
    server.close();
    setTimeout(() => process.exit(0), 5000).unref();
  }
  process.once('SIGINT', stop);
  process.once('SIGTERM', stop);
}

try {
  main(process.argv.slice(2));
} catch {
  console.error('Cannot load configuration. Check the path and the hosts list.');
  process.exitCode = 1;
}
