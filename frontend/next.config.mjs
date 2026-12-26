/** API calls go through this server so the session cookie stays same-origin. */
const api = process.env.API_URL ?? "http://127.0.0.1:8100";
export default {
  poweredByHeader: false,
  devIndicators: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
};
