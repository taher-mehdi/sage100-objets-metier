import type { ReactNode } from "react";
import { Seo, type SeoProps } from "@/components/seo/Seo";
import { SiteFooter } from "./SiteFooter";
import { SiteHeader } from "./SiteHeader";

/** Page chrome shared by every route: SEO tags, skip link, header, main landmark, footer. */
export function Layout({ seo, children }: { seo: SeoProps; children: ReactNode }) {
  return (
    <>
      <Seo {...seo} />
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <SiteHeader />
      <main id="main-content" tabIndex={-1}>
        {children}
      </main>
      <SiteFooter />
    </>
  );
}
