import Link from "next/link";
import { questionsUrl, site } from "@/config/site";
import { LogoMark } from "@/components/icons/Logo";

export function SiteFooter() {
  const year = 2026;
  return (
    <footer className="site-footer">
      <div className="container">
        <div className="site-footer__grid">
          <div className="site-footer__about">
            <Link href="/" className="brand" data-next-link="true">
              <LogoMark size={28} />
              <span className="brand__name">{site.name}</span>
              <span className="visually-hidden"> home</span>
            </Link>
            <p>
              An open-source Python SDK for Sage 100 (France) Objets Métiers, maintained by the community under the{" "}
              {site.organisation} organisation. MIT licensed.
            </p>
          </div>
          <nav aria-label="Documentation">
            <h2>Documentation</h2>
            <ul>
              <li><Link href="/docs" data-next-link="true">Introduction</Link></li>
              <li><Link href="/docs/installation" data-next-link="true">Installation</Link></li>
              <li><Link href="/reference" data-next-link="true">API reference</Link></li>
              <li><Link href="/tutorials" data-next-link="true">Tutorials</Link></li>
              <li><Link href="/compatibility" data-next-link="true">Compatibility</Link></li>
            </ul>
          </nav>
          <nav aria-label="Community">
            <h2>Community</h2>
            <ul>
              <li><Link href="/community" data-next-link="true">Community hub</Link></li>
              <li><a href={questionsUrl()} target="_blank" rel="noopener noreferrer">Ask a question</a></li>
              <li><a href={site.github.newBug} target="_blank" rel="noopener noreferrer">Report a bug</a></li>
              <li><Link href="/docs/contributing" data-next-link="true">Contribute</Link></li>
            </ul>
          </nav>
          <nav aria-label="Project">
            <h2>Project</h2>
            <ul>
              <li><a href={site.github.url} target="_blank" rel="noopener noreferrer">GitHub</a></li>
              <li><Link href="/docs/limitations-roadmap" data-next-link="true">Roadmap</Link></li>
              <li><Link href="/faq" data-next-link="true">FAQ</Link></li>
              {site.pypi.published && (
                <li><a href={site.pypi.url} target="_blank" rel="noopener noreferrer">PyPI</a></li>
              )}
            </ul>
          </nav>
        </div>
        <div className="site-footer__legal">
          <p>
            {site.name} is an independent, community-maintained project. It is not developed, endorsed or supported by
            Sage. &ldquo;Sage&rdquo;, &ldquo;Sage 100&rdquo; and related names are trademarks of The Sage Group plc or its
            licensors. The Sage Objets Métiers runtime is proprietary and is not distributed by this project.
          </p>
          <p>
            Interface built with Carbon by Sage (Apache-2.0). © {year} {site.organisation} and contributors. Code
            licensed under {site.license}.
          </p>
        </div>
      </div>
    </footer>
  );
}
