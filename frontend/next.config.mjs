/** @type {import('next').NextConfig} */
const nextConfig = {
  // Lets a separate verification server (NEXT_DIST_DIR=.next-verify) build into its own
  // directory instead of colliding with a concurrently running `npm run dev` on the
  // default .next — a shared build dir between two dev processes causes stale/mismatched
  // chunk hashes and the client 404s you've been seeing.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  output: "standalone",
  images: {
    remotePatterns: [{ protocol: "https", hostname: "res.cloudinary.com" }],
  },
};

export default nextConfig;
