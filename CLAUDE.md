# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A rental-listing search site for one user (an estate agent in Georgia). It queries listing sites **live on each search**: there is no scheduled scraping job. Design doc: https://claude.ai/artifact/28L93SDNToDymdmmAeopFX

Two Cloudflare Workers:

- `web/`: Astro 7 + React islands, TypeScript, `@astrojs/cloudflare` adapter. Serves the page and forwards `/api/*` to the search Worker through the `SEARCH` service binding (`web/src/pages/api/[...path].ts`).
- `search/`: Python Worker (Pyodide) run with `pywrangler`. Has no public URL (`workers_dev: false`) and is reached only through the binding. Pages Functions cannot run Python, which is why the backend is a separate Worker.

## Commands

Search Worker (`cd search`):

- `uv sync`: install dev tools (pywrangler, the runtime SDK and pytest).
- `uv run pytest`: run the tests. Use `uv run pytest tests/test_ssge.py::test_parse_normalizes_a_listing` for a single test.
- `uv run pywrangler dev`: run locally on :8787. Start it before the site, so the site's binding can find it through Wrangler's dev registry.
- `uv run pywrangler deploy`: deploy.

Site (`cd web`):

- `npm install`, then `npm run dev`. `dev` runs `wrangler types`, which regenerates `worker-configuration.d.ts` (gitignored).
- `npm run build`: type-checks with `astro check`, then builds.
- `npm run deploy`: deploy.

Locations: `python3 scripts/build_ssge_locations.py --pages 15` rewrites `search/src/locations.json`. That file is the single city, district and sub-district list. The search Worker reads it at runtime, and `web/src/pages/index.astro` imports it at build time.

## Architecture of the search Worker

- `entry.py` is only the runtime shell: routes, the Workers `fetch`, and the KV-backed cache. Everything else is plain Python that receives an async `fetch_text` and a `cache`, so pytest runs it without the Workers runtime.
- `service.search()` turns one of our result pages into `PAGES_PER_REQUEST` (3) source pages fetched in parallel. Each source page is cached in KV for 10 minutes; bump `CACHE_VERSION` when the `Listing` shape changes. A page that fails is retried once. The response reports each source as `ok`, `partial` or `error` and does not raise.
- Floor, furnished and the sanity price cap are filtered after fetching, because ss.ge has no URL parameters for them. Pages can therefore return fewer than 48 results.
- The response is already shaped as `clusters` (`primary` plus `copies`). M1 does no duplicate grouping, so `copies` is always empty. M2 adds grouping and owner scoring without changing the API.
- `web/src/lib/types.ts` mirrors `search/src/models.py`. Change both together.

## Source notes

- **ss.ge**: no public API. `ssge.py` reads the `__NEXT_DATA__` JSON on `home.ss.ge/en/real-estate/l/Flat/For-Rent`. Its docstring lists the query parameters, which were worked out from the site's own code. City IDs: Tbilisi 95, Batumi 96, Kutaisi 97. `offerType` is a price-level filter, not owner versus agent.
- **myhome.ge**: blocks automated clients with a Cloudflare challenge. Do not build ways around it. Access has to come from TNET, or from the user's own browser.
