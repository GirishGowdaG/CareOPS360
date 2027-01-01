export default {
  poweredByHeader: false,
  compress: false,
  experimental: { cpus: 1, proxyTimeout: 120000 },

  async rewrites() {
    return [{source:'/v1/:path*',destination:'http://127.0.0.1:8000/v1/:path*'}];
  }
};
