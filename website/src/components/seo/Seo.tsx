import Head from "next/head";
import { absoluteUrl, site } from "@/config/site";

export interface SeoProps {
  title?: string;
  description?: string;
  path: string;
  /** Social preview image under /public/og (without extension). */
  image?: "default" | "docs" | "reference" | "tutorials" | "community";
  type?: "website" | "article";
  noindex?: boolean;
  jsonLd?: Record<string, unknown> | Record<string, unknown>[];
}

/** Page title, description, canonical URL, Open Graph, Twitter card and JSON-LD. */
export function Seo({ title, description, path, image = "default", type = "website", noindex, jsonLd }: SeoProps) {
  const fullTitle = title ? `${title} | ${site.name}` : `${site.name}: ${site.tagline}`;
  const desc = description ?? site.description;
  const url = absoluteUrl(path);
  const imageUrl = absoluteUrl(`/og/${image}.png`);
  const blocks = jsonLd ? (Array.isArray(jsonLd) ? jsonLd : [jsonLd]) : [];
  return (
    <Head>
      <title>{fullTitle}</title>
      <meta name="description" content={desc} />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <link rel="canonical" href={url} />
      {noindex && <meta name="robots" content="noindex" />}
      <meta property="og:site_name" content={site.name} />
      <meta property="og:type" content={type} />
      <meta property="og:title" content={title ?? site.name} />
      <meta property="og:description" content={desc} />
      <meta property="og:url" content={url} />
      <meta property="og:image" content={imageUrl} />
      <meta property="og:image:width" content="1200" />
      <meta property="og:image:height" content="630" />
      <meta property="og:image:alt" content={`${site.name}: ${site.tagline}`} />
      <meta name="twitter:card" content="summary_large_image" />
      <meta name="twitter:title" content={title ?? site.name} />
      <meta name="twitter:description" content={desc} />
      <meta name="twitter:image" content={imageUrl} />
      {blocks.map((block, i) => (
        <script
          key={i}
          type="application/ld+json"
          // JSON-LD is built from our own data; JSON.stringify output with "<" escaped is safe here.
          dangerouslySetInnerHTML={{ __html: JSON.stringify(block).replace(/</g, "\\u003c") }}
        />
      ))}
    </Head>
  );
}

export function breadcrumbJsonLd(items: { name: string; path: string }[]) {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, i) => ({
      "@type": "ListItem",
      position: i + 1,
      name: item.name,
      item: absoluteUrl(item.path),
    })),
  };
}

export function articleJsonLd(opts: { title: string; description: string; path: string; section?: string }) {
  return {
    "@context": "https://schema.org",
    "@type": "TechArticle",
    headline: opts.title,
    description: opts.description,
    url: absoluteUrl(opts.path),
    articleSection: opts.section,
    inLanguage: "en",
    isAccessibleForFree: true,
    publisher: { "@type": "Organization", name: site.organisation },
    about: { "@type": "SoftwareSourceCode", name: site.name, codeRepository: site.github.url },
  };
}
