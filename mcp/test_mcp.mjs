import assert from 'node:assert/strict';
import worker, { resetRateLimitForTests } from './src/index.js';

async function rpc(method, params, id = 1, ip = '198.51.100.1') {
  const req = new Request('https://mcp.vulkogaydarov.art/mcp', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'CF-Connecting-IP': ip },
    body: JSON.stringify({ jsonrpc: '2.0', id, method, params }),
  });
  const res = await worker.fetch(req);
  const body = res.status === 202 ? null : await res.json();
  return { status: res.status, headers: res.headers, body };
}

// 1. Health & info GET endpoints
{
  const h = await worker.fetch(new Request('https://mcp.vulkogaydarov.art/health'));
  assert.equal(h.status, 200);
  const hj = await h.json();
  assert.equal(hj.ok, true);
  assert.equal(hj.read_only, true);
  assert.ok(hj.paintings >= 980, `expected >=980 paintings, got ${hj.paintings}`);
  console.log('PASS /health:', hj.paintings, 'paintings,', hj.featured, 'featured');
}

// 2. initialize & tools/list
{
  const init = await rpc('initialize', { protocolVersion: '2025-03-26', capabilities: {}, clientInfo: { name: 'test', version: '1.0' } });
  assert.equal(init.status, 200);
  assert.equal(init.body.result.serverInfo.name, 'vulkogaydarov-art-archive');

  const list = await rpc('tools/list', {}, 2);
  const names = list.body.result.tools.map(t => t.name);
  assert.deepEqual(names, ['search_paintings', 'get_painting', 'featured_work', 'biography', 'chronology', 'anniversary']);
  for (const t of list.body.result.tools) {
    assert.equal(t.annotations.readOnlyHint, true);
    assert.equal(t.annotations.destructiveHint, false);
  }
  console.log('PASS initialize & tools/list (6 read-only tools)');
}

// 3. Test all 6 tools + frozen boundaries + non-sale notice
{
  const s = await rpc('tools/call', { name: 'search_paintings', arguments: { motif: 'Родопи', limit: 5 } }, 3);
  const sd = s.body.result.structuredContent;
  assert.ok(sd.total_matches > 0);
  assert.ok(sd.paintings.length <= 5);
  assert.ok(sd.notice.includes('не се продават') && sd.notice.includes('not for sale'));
  console.log('PASS search_paintings("Родопи"):', sd.total_matches, 'matches');

  const g = await rpc('tools/call', { name: 'get_painting', arguments: { id: 'VG-9019' } }, 4);
  const gd = g.body.result.structuredContent;
  assert.equal(gd.found, true);
  assert.equal(gd.id, 'VG-9019');
  assert.equal(gd.has_deep_zoom, true);
  assert.ok(gd.url_bg.endsWith('/kartini/9019/'));
  assert.ok(gd.notice.includes('не се продават'));
  console.log('PASS get_painting(VG-9019):', gd.title_bg, '/', gd.title_en);

  // Withdrawn painting VG-9561 MUST NOT exist
  const g561 = await rpc('tools/call', { name: 'get_painting', arguments: { id: 'VG-9561' } }, 5);
  assert.equal(g561.body.result.structuredContent.found, false);
  console.log('PASS get_painting(VG-9561) -> withdrawn/not found');

  const fw = await rpc('tools/call', { name: 'featured_work', arguments: {} }, 6);
  const fwd = fw.body.result.structuredContent;
  assert.equal(fwd.rotation_count, 11);
  assert.ok(fwd.current.id.startsWith('VG-'));
  assert.ok(fwd.notice.includes('не се продават'));
  console.log('PASS featured_work():', fwd.current.id, fwd.current.title_bg);

  const bio = await rpc('tools/call', { name: 'biography', arguments: {} }, 7);
  const biod = bio.body.result.structuredContent;
  const bioStr = JSON.stringify(biod);
  assert.ok(bioStr.includes('1964') && bioStr.includes('1971–2003'));
  assert.ok(!/СБХ|SBH|Union of Bulgarian Artists/i.test(bioStr), 'SBH year must not be asserted');
  assert.ok(!/дарен|podkrepi|donate|support|IBAN/i.test(bioStr), 'Donations must not be mentioned');
  assert.ok(biod.notice.includes('не се продават'));
  console.log('PASS biography() frozen boundaries verified');

  const chr = await rpc('tools/call', { name: 'chronology', arguments: {} }, 8);
  const chrd = chr.body.result.structuredContent;
  const chrStr = JSON.stringify(chrd);
  assert.ok(chrd.timeline.length >= 10);
  assert.ok(!/СБХ|SBH|Union of Bulgarian Artists/i.test(chrStr));
  assert.ok(!/дарен|podkrepi|donate|IBAN/i.test(chrStr));
  console.log('PASS chronology():', chrd.timeline.length, 'milestones');

  const ann = await rpc('tools/call', { name: 'anniversary', arguments: {} }, 9);
  const annd = ann.body.result.structuredContent;
  assert.equal(annd.anniversary_number, 90);
  assert.equal(annd.iso_date, '2027-01-27');
  assert.ok(annd.bg.summary.includes('27 януари 2027'));
  assert.ok(annd.en.summary.includes('27 January 2027'));
  assert.ok(annd.notice.includes('не се продават'));
  console.log('PASS anniversary(): 90 years, 2027-01-27');
}

// 4. Rate limit enforcement (60/min per IP -> 61st returns 429)
{
  resetRateLimitForTests();
  let lastStatus = 200;
  for (let i = 1; i <= 61; i++) {
    const r = await rpc('ping', {}, i, '203.0.113.99');
    lastStatus = r.status;
  }
  assert.equal(lastStatus, 429, 'Expected 429 on 61st request');
  console.log('PASS rate limit: 61st request -> 429 Too Many Requests');
}

console.log('\nALL MCP SERVER TESTS PASSED!');
