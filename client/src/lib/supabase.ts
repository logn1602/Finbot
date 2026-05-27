import { createBrowserClient } from "@supabase/ssr";

/* Lazy-initialized Supabase client.
   Env vars are only available at runtime in the browser, not during
   Next.js static page generation at build time.  We defer creation
   to the first call so `next build` doesn't crash. */

let _client: ReturnType<typeof createBrowserClient> | null = null;

export function getSupabase() {
  if (_client) return _client;

  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

  if (!url || !key) {
    throw new Error(
      "Missing NEXT_PUBLIC_SUPABASE_URL or NEXT_PUBLIC_SUPABASE_ANON_KEY. " +
        "Add them to client/.env.local"
    );
  }

  _client = createBrowserClient(url, key);
  return _client;
}

/* Re-export for convenience — most callers just import supabase */
export const supabase = new Proxy({} as ReturnType<typeof createBrowserClient>, {
  get(_target, prop) {
    return (getSupabase() as any)[prop];
  },
});
