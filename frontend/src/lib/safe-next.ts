/** Where to go after signing in. Only a page of this site: "//evil.example" and "/\evil.example" are other sites. */
export function safeNext(next: string | null, origin: string): string {
  const url = URL.canParse(next ?? "/", origin) ? new URL(next ?? "/", origin) : null;
  return url?.origin === origin && url.pathname !== "/login" ? url.href : `${origin}/`;
}
