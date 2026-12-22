import Link from "next/link";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Breadcrumbs, Crumb } from "carbon-react/lib/components/breadcrumbs";
import Sidebar from "carbon-react/lib/components/sidebar";
import Button from "carbon-react/lib/components/button";
import Pill from "carbon-react/lib/components/pill";
import type { TocEntry } from "@/lib/content";
import { site } from "@/config/site";

export interface ShellNavItem {
  title: string;
  href: string;
}
export interface ShellNavSection {
  title: string;
  items: ShellNavItem[];
}

export interface DocsShellProps {
  nav: ShellNavSection[];
  currentHref: string;
  /** Breadcrumb trail, last entry being the current page. */
  crumbs: ShellNavItem[];
  toc?: TocEntry[];
  title: string;
  lead?: string;
  /** Pill shown above the title (version, level…). */
  badge?: ReactNode;
  /** Path of the MDX source, relative to the website folder (for "Edit this page"). */
  sourcePath?: string;
  /** Label shown at the top of the sidebar. */
  navLabel: string;
  versionLabel?: string;
  children: ReactNode;
}

function SideNav({ nav, currentHref, navLabel, versionLabel, onNavigate }: {
  nav: ShellNavSection[];
  currentHref: string;
  navLabel: string;
  versionLabel?: string;
  onNavigate?: () => void;
}) {
  return (
    <nav className="side-nav" aria-label={navLabel}>
      {versionLabel && (
        <div className="side-nav__version">
          <span>Version</span>
          <Pill pillRole="status" colorVariant="positive" size="S">{versionLabel}</Pill>
        </div>
      )}
      {nav.map((section) => (
        <div className="side-nav__section" key={section.title}>
          <p className="side-nav__title">{section.title}</p>
          <ul>
            {section.items.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  data-next-link="true"
                  aria-current={item.href === currentHref ? "page" : undefined}
                  onClick={onNavigate}
                >
                  {item.title}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  );
}

function useActiveHeading(ids: string[]): string | undefined {
  const [active, setActive] = useState<string | undefined>(ids[0]);
  useEffect(() => {
    if (ids.length === 0 || typeof IntersectionObserver === "undefined") return;
    const elements = ids.map((id) => document.getElementById(id)).filter((el): el is HTMLElement => !!el);
    const visible = new Map<string, boolean>();
    const observer = new IntersectionObserver(
      (entries) => {
        for (const e of entries) visible.set(e.target.id, e.isIntersecting);
        const first = ids.find((id) => visible.get(id));
        if (first) setActive(first);
      },
      { rootMargin: "-80px 0px -65% 0px", threshold: 0 },
    );
    elements.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, [ids]);
  return active;
}

function Toc({ toc }: { toc: TocEntry[] }) {
  const key = toc.map((t) => t.id).join("|");
  const ids = useMemo(() => (key ? key.split("|") : []), [key]);
  const active = useActiveHeading(ids);
  return (
    <nav className="toc" aria-labelledby="toc-title">
      <p className="toc__title" id="toc-title">On this page</p>
      <ul>
        {toc.map((t) => (
          <li key={t.id} className={t.depth === 3 ? "toc__depth-3" : undefined}>
            <a href={`#${t.id}`} data-active={active === t.id ? "true" : undefined}>
              {t.text}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}

/** Documentation chrome: sidebar, breadcrumbs, title, table of contents, pager and edit link. */
export function DocsShell(props: DocsShellProps) {
  const { nav, currentHref, crumbs, toc = [], title, lead, badge, sourcePath, navLabel, versionLabel, children } = props;
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const flat = nav.flatMap((s) => s.items);
  const index = flat.findIndex((i) => i.href === currentHref);
  const prev = index > 0 ? flat[index - 1] : undefined;
  const next = index >= 0 && index < flat.length - 1 ? flat[index + 1] : undefined;
  const showToc = toc.length > 1;

  return (
    <div className={showToc ? "docs-layout" : "docs-layout docs-layout--no-toc"}>
      <aside className="docs-sidebar" aria-label={`${navLabel} sidebar`}>
        <SideNav nav={nav} currentHref={currentHref} navLabel={navLabel} versionLabel={versionLabel} />
      </aside>

      <div className="docs-main">
        <div className="docs-mobile-bar">
          <Button buttonType="tertiary" size="small" iconType="list_view" onClick={() => setMobileNavOpen(true)}>
            {navLabel} menu
          </Button>
        </div>
        <Sidebar
          open={mobileNavOpen}
          onCancel={() => setMobileNavOpen(false)}
          position="left"
          size="small"
          aria-label={`${navLabel} navigation`}
          header={<strong>{navLabel}</strong>}
        >
          <SideNav
            nav={nav}
            currentHref={currentHref}
            navLabel={`${navLabel} (mobile)`}
            versionLabel={versionLabel}
            onNavigate={() => setMobileNavOpen(false)}
          />
        </Sidebar>

        <div className="docs-breadcrumbs">
          <Breadcrumbs aria-label="Breadcrumbs">
            {crumbs.map((c, i) => (
              <Crumb key={c.href} href={c.href} isCurrent={i === crumbs.length - 1}>
                {c.title}
              </Crumb>
            ))}
          </Breadcrumbs>
        </div>

        <header className="page-header">
          {badge}
          <h1>{title}</h1>
          {lead && <p className="page-header__lead">{lead}</p>}
        </header>

        <article className="prose">{children}</article>

        <div className="page-meta">
          {sourcePath ? (
            <a href={`${site.github.editBase}${sourcePath}`} target="_blank" rel="noopener noreferrer">
              Edit this page on GitHub
            </a>
          ) : (
            <span />
          )}
          <a href={site.github.newDocs} target="_blank" rel="noopener noreferrer">
            Report a documentation problem
          </a>
        </div>

        {(prev || next) && (
          <nav className="pager" aria-label="Previous and next pages">
            {prev && (
              <Link href={prev.href} data-next-link="true" rel="prev">
                <small>Previous</small>
                <strong>{prev.title}</strong>
              </Link>
            )}
            {next && (
              <Link href={next.href} data-next-link="true" rel="next" className="pager__next">
                <small>Next</small>
                <strong>{next.title}</strong>
              </Link>
            )}
          </nav>
        )}
      </div>

      {showToc && (
        <aside className="docs-toc" aria-label="Table of contents">
          <Toc toc={toc} />
        </aside>
      )}
    </div>
  );
}
