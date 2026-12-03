// Forwards /api/* to the Python search Worker through the SEARCH service binding.
// The search Worker has no public URL, so this is the only way in.

import type { APIRoute } from 'astro';
import { env } from 'cloudflare:workers';

const forward: APIRoute = async ({ request, params }) => {
  const url = new URL(request.url);
  const target = new URL(`/api/${params.path ?? ''}${url.search}`, 'https://search.internal');
  try {
    return await env.SEARCH.fetch(
      new Request(target, {
        method: request.method,
        headers: { 'content-type': request.headers.get('content-type') ?? 'application/json' },
        body: request.method === 'GET' || request.method === 'HEAD' ? undefined : await request.text(),
      }),
    );
  } catch (err) {
    console.error('search worker unreachable', err);
    return Response.json(
      { error: 'The search service is not reachable. In local dev, start it with `uv run pywrangler dev` in search/.' },
      { status: 502 },
    );
  }
};

export const GET = forward;
export const POST = forward;
