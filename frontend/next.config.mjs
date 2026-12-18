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
}

export default nextConfig
