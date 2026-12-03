// @ts-check
import { defineConfig } from 'astro/config';
import cloudflare from '@astrojs/cloudflare';
import react from '@astrojs/react';

export default defineConfig({
  output: 'server',
  adapter: cloudflare({
    // Listing photos are plain <img> tags pointing at the source sites; no image pipeline needed.
    imageService: 'passthrough',
  }),
  integrations: [react()],
});
