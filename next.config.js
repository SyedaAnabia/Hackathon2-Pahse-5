/** @type {import('next').NextConfig} */
const nextConfig = {
  // GitHub Pages configuration
   output: 'export',
  basePath: '/Hackathon2-Phase-3-',
  assetPrefix: '/Hackathon2-Phase-3-',
  
  // Environment variables
  env: {
    NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api',
  },
  
  // Image configuration for GitHub Pages
  images: {
    unoptimized: true, // Required for static export
    remotePatterns: [
      {
        protocol: 'http',
        hostname: 'localhost',
      },
      {
        protocol: 'https',
        hostname: 'your-backend-domain.com',
      },
    ],
  },
  
  trailingSlash: true,
};

module.exports = nextConfig;
