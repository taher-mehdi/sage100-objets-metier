/** @type {import('next').NextConfig} */
const nextConfig = {
  // Fully static site: no Next.js server runs in production.
  output: "export",
  trailingSlash: false,
  reactStrictMode: true,
  images: { unoptimized: true },
  compiler: { styledComponents: true },
  // Carbon's ESM build is bundled for the server, so styled-components must be
  // bundled too: otherwise _document's ServerStyleSheet uses a second instance
  // and no Carbon styles are rendered into the static HTML.
  transpilePackages: ["carbon-react", "styled-components"],
  poweredByHeader: false,
};

export default nextConfig;
