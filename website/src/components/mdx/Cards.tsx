import Link from "next/link";
import type { ReactNode } from "react";
import Icon from "carbon-react/lib/components/icon";

export function CardGrid({ children }: { children: ReactNode }) {
  return <div className="card-grid">{children}</div>;
}

export function Card({ title, href, children }: { title: string; href: string; children?: ReactNode }) {
  const external = /^https?:\/\//.test(href);
  const content = (
    <>
      <span className="link-card__title">
        {title}
        <Icon type={external ? "link" : "arrow_right"} aria-hidden />
      </span>
      {children && <span className="link-card__body">{children}</span>}
    </>
  );
  return external ? (
    <a className="link-card" href={href} target="_blank" rel="noopener noreferrer">
      {content}
    </a>
  ) : (
    <Link className="link-card" href={href} data-next-link="true">
      {content}
    </Link>
  );
}
