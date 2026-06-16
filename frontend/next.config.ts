import type { NextConfig } from "next";

// Next 16 no longer runs ESLint during `next build`, so no eslint config is needed here.
// Types are checked at build time; `tsc --noEmit` is clean.
const nextConfig: NextConfig = {};

export default nextConfig;
