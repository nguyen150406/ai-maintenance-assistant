import type { NextConfig } from "next";

// The browser only talks to this origin: /api/v1/* is proxied to the backend (or the Prism mock),
// so the session cookie is first-party and no CORS setup is needed.
// API_URL: http://localhost:8000/api/v1 (backend) or http://localhost:4010 (mock server).
const apiUrl = process.env.API_URL ?? "http://localhost:8000/api/v1";

const config: NextConfig = {
  agentRules: false, // do not generate AGENTS.md in the repo
  experimental: { agentUpgrade: false },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${apiUrl}/:path*` }];
  },
};

export default config;
