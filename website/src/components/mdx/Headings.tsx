import type { ComponentPropsWithoutRef } from "react";

function anchored(Tag: "h2" | "h3" | "h4") {
  function Heading({ id, children, ...rest }: ComponentPropsWithoutRef<"h2">) {
    return (
      <Tag id={id} {...rest}>
        {children}
        {id && (
          <a className="heading-anchor" href={`#${id}`} aria-label="Link to this section">
            #
          </a>
        )}
      </Tag>
    );
  }
  Heading.displayName = `Anchored${Tag.toUpperCase()}`;
  return Heading;
}

export const H2 = anchored("h2");
export const H3 = anchored("h3");
export const H4 = anchored("h4");
