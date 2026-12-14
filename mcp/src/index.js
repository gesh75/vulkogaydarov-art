/**
 * Read-only MCP Server for vulkogaydarov.art (Cloudflare Worker)
 * Protocol: Model Context Protocol (Streamable HTTP / JSON-RPC 2.0)
 * Endpoint: https://mcp.vulkogaydarov.art/mcp (also accepts POST /)
 *
 * Strictly read-only, zero auth keys, zero personal data, per-IP rate limit.
 * Paintings are NOT for sale — stated in every tool response.
 */

import CATALOG from './catalog.generated.json' with { type: 'json' };

const SITE = 'https://vulkogaydarov.art';
const SERVER_INFO = {
  name: 'vulkogaydarov-art-archive',
  version: '1.0.0',
};
const PROTOCOL_VERSION = '2025-03-26';

const NOTICE_BG = 'Картините на Вълко Гайдаров не се продават. Това е некомерсиален дигитален художествен архив с образователна и изследователска цел — https://vulkogaydarov.art';
const NOTICE_EN = 'Vulko Gaydarov’s paintings are not for sale. This is a non-commercial digital art archive for education and research — https://vulkogaydarov.art/en/';
const NOTICE_BOTH = `${NOTICE_BG}\n${NOTICE_EN}`;

// Per-isolate sliding-window rate limiter (60 requests / 60s per client IP)
const RATE_LIMIT_MAX = 60;
const RATE_LIMIT_WINDOW_MS = 60_000;
const ipHits = new Map();

export function resetRateLimitForTests() {
  ipHits.clear();
}

function checkRateLimit(ip, now = Date.now()) {
  const key = ip || 'unknown';
  let bucket = ipHits.get(key);
  if (!bucket) {
    bucket = [];
    ipHits.set(key, bucket);
  }
  const cutoff = now - RATE_LIMIT_WINDOW_MS;
  while (bucket.length && bucket[0] <= cutoff) bucket.shift();
  if (bucket.length >= RATE_LIMIT_MAX) {
    const retryAfterSec = Math.max(1, Math.ceil((bucket[0] + RATE_LIMIT_WINDOW_MS - now) / 1000));
    return { allowed: false, remaining: 0, retryAfterSec };
  }
  bucket.push(now);
  if (ipHits.size > 5000) {
    for (const [k, v] of ipHits) {
      if (!v.length || v[v.length - 1] <= cutoff) ipHits.delete(k);
    }
  }
  return { allowed: true, remaining: RATE_LIMIT_MAX - bucket.length, retryAfterSec: 0 };
}

// Lookup index for O(1) get_painting
const BY_NUM = new Map(CATALOG.paintings.map(p => [p.num, p]));

const TOOLS = [
  {
    name: 'search_paintings',
    description: 'Search the digital archive of Bulgarian painter Vulko Gaydarov (1937–2009) by motif, year, technique, or free-text query (BG or EN). Paintings are not for sale.',
    inputSchema: {
      type: 'object',
      properties: {
        motif: { type: 'string', description: 'Motif or theme keyword (e.g., "Родопи", "есен", "море", "портрет", "autumn", "mountain", "Rhodopes")' },
        year: { type: 'integer', description: 'Creation year (e.g., 1969, 1983, 2006, 2009)' },
        technique: { type: 'string', description: 'Technique keyword (e.g., "масло", "акрил", "акварел", "oil", "acrylic", "watercolour")' },
        query: { type: 'string', description: 'General search text matching title, catalogue number (e.g. VG-9019), note, or alternative title' },
        limit: { type: 'integer', description: 'Maximum results to return (1–25, default 10)', minimum: 1, maximum: 25 },
      },
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'get_painting',
    description: 'Get full catalog metadata (BG and EN title, year, technique, size, archival note, image URL, and links to vulkogaydarov.art) for a specific painting ID such as VG-9019 or 9019.',
    inputSchema: {
      type: 'object',
      properties: {
        id: { type: 'string', description: 'Catalogue ID (e.g., "VG-9019", "p9019", or "9019")' },
      },
      required: ['id'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'featured_work',
    description: 'Get the current featured work (“Избрана творба”) and the curated rotation from featured.json on vulkogaydarov.art.',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'biography',
    description: 'Get the verified bilingual (BG/EN) biography of Vulko Gaydarov (1937–2009) with canonical archive links.',
    inputSchema: {
      type: 'object',
      properties: {
        lang: { type: 'string', enum: ['bg', 'en', 'both'], description: 'Preferred language (default: "both")' },
      },
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'chronology',
    description: 'Get the verified key dates in the life and artistic career of Vulko Gaydarov (1937–2009) and the 2027 90th Birth Anniversary.',
    inputSchema: {
      type: 'object',
      properties: {
        lang: { type: 'string', enum: ['bg', 'en', 'both'], description: 'Preferred language (default: "both")' },
      },
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'anniversary',
    description: 'Get verified details about the 90th Birth Anniversary of Vulko Gaydarov on 27 January 2027.',
    inputSchema: {
      type: 'object',
      properties: {
        lang: { type: 'string', enum: ['bg', 'en', 'both'], description: 'Preferred language (default: "both")' },
      },
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
];

function norm(s) {
  return String(s || '').toLowerCase().trim();
}

function handleSearchPaintings(args = {}) {
  const motif = norm(args.motif);
  const tech = norm(args.technique);
  const query = norm(args.query);
  const year = args.year != null && args.year !== '' ? Number(args.year) : null;
  const limit = Math.min(25, Math.max(1, Number(args.limit) || 10));

  const matches = [];
  for (const p of CATALOG.paintings) {
    if (year && p.year !== year) continue;
    const hayTech = `${p.technique_bg} ${p.technique_en}`.toLowerCase();
    if (tech && !hayTech.includes(tech)) continue;
    const hayAll = [
      p.id, p.num, p.title_bg, p.title_en,
      p.technique_bg, p.technique_en,
      p.note_bg, p.note_en,
      ...(p.alt_titles || []),
    ].join(' ').toLowerCase();
    if (motif && !hayAll.includes(motif)) continue;
    if (query && !hayAll.includes(query)) continue;
    matches.push({
      id: p.id,
      title_bg: p.title_bg,
      title_en: p.title_en,
      year: p.year,
      technique_bg: p.technique_bg || null,
      technique_en: p.technique_en || null,
      image_url: p.image_url,
      url_bg: p.url_bg,
      url_en: p.url_en,
    });
  }

  return {
    total_archive_paintings: CATALOG.total_paintings,
    total_matches: matches.length,
    returned: Math.min(matches.length, limit),
    paintings: matches.slice(0, limit),
    browse_all_bg: `${SITE}/kartini/`,
    browse_all_en: `${SITE}/en/paintings/`,
    notice: NOTICE_BOTH,
  };
}

function handleGetPainting(args = {}) {
  const raw = String(args.id || '').trim();
  const m = raw.match(/(\d{4})/);
  const p = m ? BY_NUM.get(m[1]) : null;
  if (!p) {
    return {
      found: false,
      requested_id: raw,
      message_bg: `Не е намерена картина с номер „${raw}“ в каталога. Разгледайте каталога на ${SITE}/kartini/`,
      message_en: `No painting with ID "${raw}" was found in the catalog. Browse the archive at ${SITE}/en/paintings/`,
      notice: NOTICE_BOTH,
    };
  }
  return {
    found: true,
    id: p.id,
    title_bg: p.title_bg,
    title_en: p.title_en,
    year: p.year,
    technique_bg: p.technique_bg || null,
    technique_en: p.technique_en || null,
    size: p.size || null,
    collection: p.collection || null,
    note_bg: p.note_bg || null,
    note_en: p.note_en || null,
    alt_titles: p.alt_titles || [],
    has_deep_zoom: p.has_deep_zoom,
    image_url: p.image_url,
    thumb_url: p.thumb_url,
    url_bg: p.url_bg,
    url_en: p.url_en,
    notice: NOTICE_BOTH,
  };
}

function handleFeaturedWork() {
  const list = CATALOG.featured || [];
  const dayIndex = Math.floor(Date.now() / 86_400_000) % Math.max(1, list.length);
  const current = list[dayIndex] || null;
  return {
    current,
    rotation_count: list.length,
    all_featured: list,
    archive_url_bg: `${SITE}/`,
    archive_url_en: `${SITE}/en/`,
    notice: NOTICE_BOTH,
  };
}

function handleBiography(args = {}) {
  const lang = args.lang || 'both';
  const bg = {
    name: 'Вълко Гайдаров (27 януари 1937 – 7 февруари 2009)',
    summary: 'Български художник живописец от Родопите. Роден на 27 януари 1937 г. в Девин. Завършва Художествената академия в София през 1964 г. при проф. Ненко Балкански. Работи в Художествена галерия – Смолян от основаването ѝ през 1964 г. като уредник и дългогодишен директор (1971–2003), инициатор на международните есенни пленери по живопис в Смолян (1981–1998). Носител на орден „Кирил и Методий“ III и I ст. (1976, 1984), орден „Червено знаме на труда“ (1987), Златен плакет на Община Смолян (2007) и Почетен гражданин на Девин (2012, посмъртно). Починал на 7 февруари 2009 г. в София, погребан на 9 февруари 2009 г. в Девин.',
    url: `${SITE}/biografiya/`,
    gallery_history_url: `${SITE}/galeriya-smolyan/`,
  };
  const en = {
    name: 'Vulko Gaydarov (27 January 1937 – 7 February 2009)',
    summary: 'Bulgarian painter from the Rhodope Mountains. Born on 27 January 1937 in Devin. Graduated from the National Academy of Arts in Sofia in 1964 under Prof. Nenko Balkanski. Worked at the Art Gallery – Smolyan from its founding in 1964 as curator and longtime director (1971–2003), organising the international autumn painting plein-airs in Smolyan (1981–1998). Recipient of the Order of Saints Cyril and Methodius 3rd and 1st class (1976, 1984), the Order of the Red Banner of Labour (1987), the Gold Plaque of the Municipality of Smolyan (2007), and posthumously named Honorary Citizen of Devin (2012). Died on 7 February 2009 in Sofia and was buried on 9 February 2009 in Devin.',
    url: `${SITE}/en/biography/`,
    gallery_history_url: `${SITE}/en/smolyan-gallery/`,
  };
  const out = { notice: NOTICE_BOTH };
  if (lang === 'bg') out.bg = bg;
  else if (lang === 'en') out.en = en;
  else { out.bg = bg; out.en = en; }
  return out;
}

function handleChronology(args = {}) {
  const lang = args.lang || 'both';
  const items = [
    { year: '1937', bg: '27 януари 1937 г. — роден в Девин.', en: '27 January 1937 — born in Devin, Bulgaria.' },
    { year: '1964', bg: 'Завършва Художествената академия в София при проф. Ненко Балкански; постъпва като уредник в новооснованата Художествена галерия – Смолян.', en: 'Graduates from the National Academy of Arts in Sofia under Prof. Nenko Balkanski; appointed curator at the newly founded Art Gallery – Smolyan.' },
    { year: '1969', bg: 'Първа самостоятелна изложба в Смолян (май 1969 г., с поздравителна телеграма от проф. Ненко Балкански).', en: 'First solo exhibition in Smolyan (May 1969, with a congratulatory telegram from Prof. Nenko Balkanski).' },
    { year: '1971–2003', bg: 'Директор на Художествена галерия – Смолян.', en: 'Director of the Art Gallery – Smolyan.' },
    { year: '1976 / 1984', bg: 'Удостоен с орден „Кирил и Методий“ III ст. (1976) и I ст. (1984).', en: 'Awarded the Order of Saints Cyril and Methodius, 3rd class (1976) and 1st class (1984).' },
    { year: '1981–1998', bg: 'Организира 18 международни есенни пленера по живопис в Смолян (180 художници от 26 страни).', en: 'Organises 18 international autumn painting plein-airs in Smolyan (180 artists from 26 countries).' },
    { year: '1983', bg: 'Откриване на новата сграда на Художествена галерия – Смолян и Петата ОХИ „РОДОПА ’83“.', en: 'Opening of the new Art Gallery – Smolyan building and the 5th “Rodopa ’83” General Art Exhibition.' },
    { year: '1987', bg: 'Орден „Червено знаме на труда“; самостоятелна изложба в ОХГ – Смолян (31 юли 1987 г.).', en: 'Order of the Red Banner of Labour; solo exhibition at the District Art Gallery – Smolyan (31 July 1987).' },
    { year: '1988', bg: 'Самостоятелни изложби в Пазарджик (слово на проф. Атанас Божков) и Пафос, Кипър.', en: 'Solo exhibitions in Pazardzhik (address by Prof. Atanas Bozhkov) and Paphos, Cyprus.' },
    { year: '2007', bg: 'Златен плакет на Община Смолян.', en: 'Gold Plaque of the Municipality of Smolyan.' },
    { year: '2009', bg: 'Починал на 7 февруари 2009 г. в София; погребан на 9 февруари 2009 г. в Девин.', en: 'Died on 7 February 2009 in Sofia; buried on 9 February 2009 in Devin.' },
    { year: '2012', bg: 'Почетен гражданин на Девин (посмъртно).', en: 'Named Honorary Citizen of Devin (posthumously).' },
    { year: '2027', bg: '27 януари 2027 г. — 90 години от рождението на Вълко Гайдаров.', en: '27 January 2027 — 90th Birth Anniversary of Vulko Gaydarov.' },
  ];
  const filtered = items.map(x => (lang === 'bg' ? { year: x.year, event: x.bg } : lang === 'en' ? { year: x.year, event: x.en } : x));
  return {
    timeline: filtered,
    url_bg: `${SITE}/hronologia/`,
    url_en: `${SITE}/en/timeline/`,
    notice: NOTICE_BOTH,
  };
}

function handleAnniversary(args = {}) {
  const lang = args.lang || 'both';
  const bg = {
    title: '90 години от рождението на Вълко Гайдаров (1937–2009)',
    date: '27 януари 2027 г.',
    summary: 'На 27 януари 2027 г. се навършват 90 години от рождението на Вълко Гайдаров (роден на 27 януари 1937 г. в Девин). Дигиталният архив събира близо хиляда запазени творби, преса, архивни документи и филми в подготовка за юбилейната 2027 година.',
    url: `${SITE}/izlozhbi/`,
  };
  const en = {
    title: '90th Birth Anniversary of Vulko Gaydarov (1937–2009)',
    date: '27 January 2027',
    summary: '27 January 2027 marks the 90th birth anniversary of Bulgarian painter Vulko Gaydarov (born 27 January 1937 in Devin). The digital archive brings together nearly one thousand preserved works, press coverage, archival documents, and films ahead of the 2027 anniversary year.',
    url: `${SITE}/en/exhibitions/`,
  };
  const out = { anniversary_number: 90, iso_date: '2027-01-27', notice: NOTICE_BOTH };
  if (lang === 'bg') out.bg = bg;
  else if (lang === 'en') out.en = en;
  else { out.bg = bg; out.en = en; }
  return out;
}

function dispatchTool(name, args) {
  switch (name) {
    case 'search_paintings': return handleSearchPaintings(args);
    case 'get_painting': return handleGetPainting(args);
    case 'featured_work': return handleFeaturedWork();
    case 'biography': return handleBiography(args);
    case 'chronology': return handleChronology(args);
    case 'anniversary': return handleAnniversary(args);
    default: return null;
  }
}

const CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Accept, Mcp-Session-Id',
  'X-Content-Type-Options': 'nosniff',
};

function jsonResp(obj, status = 200, extra = {}) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', ...CORS_HEADERS, ...extra },
  });
}

function handleJsonRpc(msg) {
  if (!msg || typeof msg !== 'object' || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string') {
    return { status: 400, body: { jsonrpc: '2.0', id: msg?.id ?? null, error: { code: -32600, message: 'Invalid JSON-RPC 2.0 request' } } };
  }
  const { id, method, params } = msg;

  // Notifications (no id) return 202 Accepted
  if (id === undefined || id === null) {
    if (method === 'notifications/initialized' || method.startsWith('notifications/')) {
      return { status: 202, body: null };
    }
  }

  if (method === 'initialize') {
    return {
      status: 200,
      body: {
        jsonrpc: '2.0',
        id,
        result: {
          protocolVersion: PROTOCOL_VERSION,
          capabilities: { tools: { listChanged: false } },
          serverInfo: SERVER_INFO,
          instructions: NOTICE_BOTH,
        },
      },
    };
  }

  if (method === 'ping') {
    return { status: 200, body: { jsonrpc: '2.0', id, result: {} } };
  }

  if (method === 'tools/list') {
    return { status: 200, body: { jsonrpc: '2.0', id, result: { tools: TOOLS } } };
  }

  if (method === 'tools/call') {
    const toolName = params?.name;
    const toolArgs = params?.arguments || {};
    const data = dispatchTool(toolName, toolArgs);
    if (!data) {
      return {
        status: 200,
        body: { jsonrpc: '2.0', id, error: { code: -32602, message: `Unknown tool: ${toolName}` } },
      };
    }
    return {
      status: 200,
      body: {
        jsonrpc: '2.0',
        id,
        result: {
          content: [{ type: 'text', text: JSON.stringify(data, null, 2) }],
          structuredContent: data,
          isError: false,
        },
      },
    };
  }

  return {
    status: 200,
    body: { jsonrpc: '2.0', id: id ?? null, error: { code: -32601, message: `Method not found: ${method}` } },
  };
}

export default {
  async fetch(request) {
    const url = new URL(request.url);

    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: CORS_HEADERS });
    }

    if (request.method === 'GET' && url.pathname === '/health') {
      return jsonResp({
        ok: true,
        server: SERVER_INFO,
        paintings: CATALOG.total_paintings,
        featured: CATALOG.featured.length,
        read_only: true,
      });
    }

    if (request.method === 'GET' && (url.pathname === '/' || url.pathname === '/mcp')) {
      return jsonResp({
        name: 'Vulko Gaydarov Digital Archive — MCP Server',
        endpoint: 'https://mcp.vulkogaydarov.art/mcp',
        protocol: `MCP Streamable HTTP (${PROTOCOL_VERSION})`,
        read_only: true,
        authentication: 'none',
        rate_limit: `${RATE_LIMIT_MAX} requests / 60s per IP`,
        tools: TOOLS.map(t => t.name),
        archive_bg: `${SITE}/`,
        archive_en: `${SITE}/en/`,
        notice: NOTICE_BOTH,
      });
    }

    if (request.method === 'POST' && (url.pathname === '/mcp' || url.pathname === '/')) {
      const ip = request.headers.get('CF-Connecting-IP') || request.headers.get('X-Forwarded-For') || 'local';
      const rl = checkRateLimit(ip);
      if (!rl.allowed) {
        return jsonResp(
          { jsonrpc: '2.0', id: null, error: { code: -32000, message: 'Rate limit exceeded. Please retry later.' } },
          429,
          { 'Retry-After': String(rl.retryAfterSec) }
        );
      }

      let payload;
      try {
        payload = await request.json();
      } catch {
        return jsonResp({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error: invalid JSON' } }, 400);
      }

      const res = handleJsonRpc(payload);
      if (res.status === 202) {
        return new Response(null, { status: 202, headers: CORS_HEADERS });
      }
      return jsonResp(res.body, res.status, { 'X-RateLimit-Remaining': String(rl.remaining) });
    }

    return jsonResp({ error: 'Not Found' }, 404);
  },
};
