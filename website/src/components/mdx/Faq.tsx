import { createContext, useContext } from "react";
import { Accordion } from "carbon-react/lib/components/accordion";
import { InlineMarkdown } from "./InlineMarkdown";
import { slugify } from "@/lib/slug";

export interface FaqItem {
  group: string;
  question: string;
  answer: string;
}

export const FaqContext = createContext<FaqItem[]>([]);

/** FAQ rendered from the page frontmatter as Carbon accordions, grouped. */
export function FaqList() {
  const items = useContext(FaqContext);
  const groups = [...new Set(items.map((i) => i.group))];
  return (
    <div className="faq">
      {groups.map((group) => (
        <section key={group} aria-labelledby={`faq-${slugify(group)}`} className="faq__group">
          <h2 id={`faq-${slugify(group)}`}>{group}</h2>
          {items
            .filter((i) => i.group === group)
            .map((item) => (
              <Accordion
                key={item.question}
                id={`q-${slugify(item.question)}`}
                title={item.question}
                borders="default"
                size="medium"
              >
                <p className="faq__answer">
                  <InlineMarkdown text={item.answer} />
                </p>
              </Accordion>
            ))}
        </section>
      ))}
    </div>
  );
}
