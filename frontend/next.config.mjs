/** @type {import('next').NextConfig} */
const nextConfig = {
  // Allow HMR requests when the dev server is opened through the local LAN address.
  allowedDevOrigins: ['10.161.53.248'],
  typescript: {
    ignoreBuildErrors: false,
  },
  images: {
    unoptimized: true,
  },
  async headers() {
    return [{
      source: '/(.*)',
      headers: [
        { key: 'X-Content-Type-Options', value: 'nosniff' },
        { key: 'X-Frame-Options', value: 'DENY' },
        { key: 'Referrer-Policy', value: 'no-referrer' },
        { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
        { key: 'Content-Security-Policy', value: "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-eval' 'unsafe-inline'; worker-src 'self' blob:; connect-src 'self' http://127.0.0.1:8000 http://localhost:8000; font-src 'self' data:; frame-ancestors 'none'" },
      ],
    }]
  },
}

export default nextConfig
