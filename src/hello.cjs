'use strict';

const maxHello = 64 * 1024;
const maxWire = maxHello + 128 * 5;

function requireValid(ok) {
  if (!ok) throw new Error('Invalid or unsupported TLS ClientHello');
}

// Returns null when another TCP segment or TLS record is needed.
// A ClientHello can span multiple records. Preserve the original bytes,
// including any TLS 1.3 records that arrived in the same TCP read.
function readTarget(wire, targets) {
  let offset = 0, size = 0, needed = 0;
  const pieces = [];
  while (offset + 5 <= wire.length) {
    requireValid(wire[offset] === 22 && wire[offset + 1] === 3);
    const n = wire.readUInt16BE(offset + 3);
    requireValid(n > 0 && n <= 16384 && pieces.length < 128);
    offset += 5;
    if (offset + n > wire.length) {
      requireValid(wire.length <= maxWire);
      return null;
    }
    pieces.push(wire.subarray(offset, offset + n));
    offset += n;
    size += n;
    if (size < 4 || (needed && size < needed)) continue;
    const hello = Buffer.concat(pieces, size);
    if (!needed) {
      requireValid(hello[0] === 1);
      needed = 4 + hello.readUIntBE(1, 3);
      requireValid(needed <= maxHello);
    }
    if (size >= needed) return parseName(hello.subarray(4, needed), targets);
  }
  requireValid(wire.length <= maxWire);
  return null;
}

function parseName(body, targets) {
  let pos = 0;
  function take(length, limit = body.length) {
    requireValid(pos + length <= limit);
    pos += length;
    return body.subarray(pos - length, pos);
  }
  const u16 = (limit) => take(2, limit).readUInt16BE(0);
  take(34); // legacy_version and random
  take(take(1)[0]); // legacy_session_id
  take(u16()); // cipher suites
  take(take(1)[0]); // compression methods
  requireValid(u16() === body.length - pos);
  let name;
  while (pos < body.length) {
    const type = u16(), len = u16();
    if (type !== 0) {
      take(len);
      continue;
    }
    // Only a single exact DNS server_name is supported.
    const end = pos + len;
    requireValid(!name && end <= body.length && u16(end) === len - 2);
    requireValid(take(1, end)[0] === 0);
    const hostname = take(u16(end), end).toString('latin1');
    requireValid(pos === end && /^[a-zA-Z0-9.-]+$/.test(hostname));
    name = targets.find(t => t === hostname.toLowerCase());
    requireValid(name);
  }
  requireValid(name);
  return name;
}

module.exports = { readTarget };
