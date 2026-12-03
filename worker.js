/**
 * Cloudflare Worker guard for Deep Zoom tile endpoints (/img/dzi/*).
 * Configured via `assets.run_worker_first: ["/img/dzi/*"]` so all other static
 * routes continue using Cloudflare's direct edge asset caching with zero Worker overhead.
 */
const DZI_TILE_RE = /^\/img\/dzi\/[A-Za-z0-9]+-[0-9a-f]{8}\/\d+\/\d+_\d+\.webp$/;
const PROD_ORIGIN = 'https://vulkogaydarov.art';

function isLocalHost(hostname) {
  return hostname === 'localhost' || hostname === '127.0.0.1';
}

function isAllowedRequest(request, reqUrl) {
  const sfs = (request.headers.get('Sec-Fetch-Site') || '').trim().toLowerCase();
  const sfm = (request.headers.get('Sec-Fetch-Mode') || '').trim().toLowerCase();
  const sfd = (request.headers.get('Sec-Fetch-Dest') || '').trim().toLowerCase();

  // Block direct top-level browser tab navigation to raw tile URLs.
  if (sfm === 'navigate' || sfd === 'document') {
    return false;
  }

  // Modern browsers send Fetch Metadata headers.
  if (sfs) {
    return sfs === 'same-origin';
  }

  // Fallback for clients omitting Sec-Fetch-Site: require strict same-origin Referer.
  const referer = request.headers.get('Referer');
  if (!referer) {
    return false;
  }
  try {
    const refUrl = new URL(referer);
    if (refUrl.origin === PROD_ORIGIN) {
      return true;
    }
    if (
      isLocalHost(reqUrl.hostname) &&
      (refUrl.protocol === 'http:' || refUrl.protocol === 'https:') &&
      isLocalHost(refUrl.hostname)
    ) {
      return true;
    }
  } catch (_) {
    return false;
  }
  return false;
}

function forbidden() {
  return new Response('Forbidden', {
    status: 403,
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
    },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (!url.pathname.startsWith('/img/dzi/')) {
      return env.ASSETS.fetch(request);
    }

    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return new Response('Method Not Allowed', {
        status: 405,
        headers: {
          Allow: 'GET, HEAD',
          'Cache-Control': 'no-store',
        },
      });
    }

    if (!DZI_TILE_RE.test(url.pathname)) {
      return forbidden();
    }

    if (!isAllowedRequest(request, url)) {
      return forbidden();
    }

    const assetRes = await env.ASSETS.fetch(request);
    const headers = new Headers(assetRes.headers);
    headers.set('Cache-Control', 'private, max-age=86400');
    headers.set('Vary', 'Sec-Fetch-Site, Referer');
    headers.set('X-Content-Type-Options', 'nosniff');
    headers.set('X-Robots-Tag', 'noindex, noimageindex');

    return new Response(assetRes.body, {
      status: assetRes.status,
      statusText: assetRes.statusText,
      headers,
    });
  },
};
