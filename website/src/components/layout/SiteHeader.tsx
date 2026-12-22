import Link from "next/link";
import { useRouter } from "next/router";
import { useState } from "react";
import NavigationBar from "carbon-react/lib/components/navigation-bar";
import { Menu, MenuFullscreen, MenuItem } from "carbon-react/lib/components/menu";
import IconButton from "carbon-react/lib/components/icon-button";
import Icon from "carbon-react/lib/components/icon";
import { mainNav, site } from "@/config/site";
import { LogoMark } from "@/components/icons/Logo";
import { GitHubIcon } from "@/components/icons/GitHubIcon";
import { useSearch } from "@/components/search/SearchContext";

function isCurrent(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function SiteHeader() {
  const router = useRouter();
  const path = router.asPath.split(/[?#]/)[0] ?? "/";
  const search = useSearch();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="site-header">
      <NavigationBar navigationType="white" ariaLabel="Main" position="sticky" orientation="top" offset="0">
        <div className="container site-header__inner">
          <Link href="/" className="brand" data-next-link="true">
            <LogoMark size={32} />
            <span className="brand__name">{site.name}</span>
            <span className="brand__org">{site.organisation}</span>
            <span className="visually-hidden"> home</span>
          </Link>

          <div className="site-header__nav desktop-only">
            <Menu menuType="white">
              {mainNav.slice(1).map((item) => (
                <MenuItem
                  key={item.href}
                  href={item.href}
                  selected={isCurrent(path, item.href)}
                  ariaCurrent={isCurrent(path, item.href) ? "page" : undefined}
                >
                  {item.label}
                </MenuItem>
              ))}
            </Menu>
          </div>

          <div className="site-header__actions">
            <button type="button" className="search-trigger" onClick={search.open} aria-label="Search the documentation (shortcut: slash)">
              <Icon type="search" aria-hidden />
              <span className="search-trigger__label">Search</span>
              <kbd>/</kbd>
            </button>
            <a className="header-icon-link desktop-only" href={site.github.url} target="_blank" rel="noopener noreferrer" aria-label="PySage100 on GitHub (opens in a new tab)">
              <GitHubIcon />
            </a>
            <span className="mobile-only">
              <IconButton aria-label="Open the main menu" onClick={() => setMenuOpen(true)}>
                <Icon type="list_view" />
              </IconButton>
            </span>
          </div>
        </div>
      </NavigationBar>

      {/* Carbon renders MenuFullscreen as a list item: it must sit inside a Menu. */}
      <div className="mobile-menu-host">
        <Menu menuType="white" aria-label="Mobile">
          <MenuFullscreen isOpen={menuOpen} onClose={() => setMenuOpen(false)} aria-label="Main menu">
            {mainNav.map((item) => (
              <MenuItem
                key={item.href}
                href={item.href}
                onClick={() => setMenuOpen(false)}
                ariaCurrent={isCurrent(path, item.href) ? "page" : undefined}
              >
                {item.label}
              </MenuItem>
            ))}
            <MenuItem href={site.github.url} target="_blank" rel="noopener noreferrer">
              GitHub
            </MenuItem>
          </MenuFullscreen>
        </Menu>
      </div>
    </header>
  );
}
