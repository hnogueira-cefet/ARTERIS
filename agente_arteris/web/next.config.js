/** @type {import('next').NextConfig} */
const apiInternal =
  process.env.API_INTERNAL_URL || "http://127.0.0.1:8001";

const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${apiInternal.replace(/\/$/, "")}/api/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
