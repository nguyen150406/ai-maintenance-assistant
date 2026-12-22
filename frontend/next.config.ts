import type { NextConfig } from "next";

// The browser only talks to this origin: /api/v1/* is proxied to the backend (or the Prism mock),
// so the session cookie is first-party and no CORS setup is needed.
// API_URL: http://localhost:8000/api/v1 (backend) or http://localhost:4010 (mock server).
const apiUrl = process.env.API_URL ?? "http://localhost:8000/api/v1";

const config: NextConfig = {
  agentRules: false, // do not generate AGENTS.md in the repo
  // an answer can take longer than Next.js waits for a proxied request by default (30 s)
  experimental: { agentUpgrade: false, proxyTimeout: 120_000 },
  poweredByHeader: false,
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Frame-Options", value: "DENY" }, // no other site may show AMA inside its own page
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${apiUrl}/:path*` }];
  },
};

export default config;
