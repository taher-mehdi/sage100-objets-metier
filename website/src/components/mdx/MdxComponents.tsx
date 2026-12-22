import type { MDXComponents } from "mdx/types";
import Button from "carbon-react/lib/components/button";
import { site } from "@/config/site";
import { ArchitectureDiagram } from "./ArchitectureDiagram";
import { Callout } from "./Callout";
import { Card, CardGrid } from "./Cards";
import { CodeBlock } from "./CodeBlock";
import { FaqList } from "./Faq";
import { H2, H3, H4 } from "./Headings";
import { ProseLink, Table } from "./ProseLink";
import { Status } from "./Status";

function CompatibilityReportButton() {
  return (
    <p>
      <Button buttonType="primary" href={site.github.newCompatibility} target="_blank" rel="noopener noreferrer" iconType="link" iconPosition="after">
        Open a compatibility report on GitHub
      </Button>
    </p>
  );
}

/** Components available in every MDX file, plus HTML element overrides. */
export const mdxComponents: MDXComponents = {
  pre: CodeBlock as NonNullable<MDXComponents["pre"]>,
  a: ProseLink,
  table: Table,
  h2: H2,
  h3: H3,
  h4: H4,
  Callout,
  Status,
  Card,
  CardGrid,
  ArchitectureDiagram,
  FaqList,
  CompatibilityReportButton,
};
