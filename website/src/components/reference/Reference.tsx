import { createContext, Fragment, useContext } from "react";
import Link from "next/link";
import Pill from "carbon-react/lib/components/pill";
import type { ApiClass, ApiField, ApiFunction, ApiMethod, ApiProperty, Docstring } from "@/lib/api";
import { InlineMarkdown } from "@/components/mdx/InlineMarkdown";
import { CopyButton } from "@/components/mdx/CopyButton";

/** Public symbol name → reference URL, computed at build time. */
export const SymbolContext = createContext<Record<string, string>>({});

/** Renders a Python type expression, linking names that have a reference entry. */
export function TypeExpr({ text }: { text: string | null | undefined }) {
  const symbols = useContext(SymbolContext);
  if (!text) return null;
  const parts = text.split(/([A-Za-z_][A-Za-z0-9_]*)/);
  return (
    <code className="api-type">
      {parts.map((part, i) => {
        const href = symbols[part];
        return href ? (
          <Link key={i} href={href} data-next-link="true">
            {part}
          </Link>
        ) : (
          <Fragment key={i}>{part}</Fragment>
        );
      })}
    </code>
  );
}

function CodeSnippet({ code }: { code: string }) {
  return (
    <div className="code-block">
      <div className="code-block__bar">
        <span className="code-block__lang">Python</span>
        <span className="code-block__copy">
          <CopyButton getText={() => code} />
        </span>
      </div>
      <pre tabIndex={0}>
        <code>{code}</code>
      </pre>
    </div>
  );
}

export function DocstringView({ doc, compact = false }: { doc: Docstring; compact?: boolean }) {
  return (
    <div className="api-doc">
      {doc.summary && (
        <p className="api-doc__summary">
          <InlineMarkdown text={doc.summary} />
        </p>
      )}
      {doc.body.map((b, i) =>
        b.type === "code" ? (
          <CodeSnippet key={i} code={b.text} />
        ) : (
          <p key={i}>
            <InlineMarkdown text={b.text} />
          </p>
        ),
      )}
      {!compact &&
        doc.sections.map((s) => (
          <div key={s.title} className="api-doc__section">
            <h5>{s.title}</h5>
            {s.note && (
              <p>
                <InlineMarkdown text={s.note} />
              </p>
            )}
            {s.items.length > 0 && (
              <dl>
                {s.items.map((item) => (
                  <Fragment key={item.name}>
                    <dt>
                      <code>{item.name}</code>
                    </dt>
                    <dd>
                      <InlineMarkdown text={item.text} />
                    </dd>
                  </Fragment>
                ))}
              </dl>
            )}
            {s.blocks.map((b, i) =>
              b.type === "code" ? (
                <CodeSnippet key={i} code={b.text} />
              ) : (
                <p key={i}>
                  <InlineMarkdown text={b.text} />
                </p>
              ),
            )}
          </div>
        ))}
    </div>
  );
}

function Inherited({ from }: { from?: string }) {
  return from ? <span className="api-inherited">inherited from <TypeExpr text={from} /></span> : null;
}

function FieldsTable({ fields, owner }: { fields: ApiField[]; owner: string }) {
  if (fields.length === 0) return null;
  return (
    <div className="table-wrap" role="region" aria-label={`${owner} fields`} tabIndex={0}>
      <table className="api-table">
        <thead>
          <tr>
            <th scope="col">Attribute</th>
            <th scope="col">Sage property</th>
            <th scope="col">Type</th>
            <th scope="col">Description</th>
          </tr>
        </thead>
        <tbody>
          {fields.map((f) => (
            <tr key={f.name} id={`${owner}.${f.name}`}>
              <td>
                <code>{f.name}</code>
              </td>
              <td>
                <code>{f.sageName}</code>
              </td>
              <td>
                <TypeExpr text={f.target ? `${f.target} | None` : f.pythonType} />
              </td>
              <td>
                <InlineMarkdown text={f.doc} /> <Inherited from={f.inheritedFrom} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MethodView({ owner, m }: { owner: string; m: ApiMethod }) {
  const prefix = m.kind === "method" ? "" : `@${m.kind} `;
  return (
    <div className="api-member" id={`${owner}.${m.name}`}>
      <h4 className="api-signature">
        <span className="api-signature__prefix">{prefix}</span>
        <span className="api-signature__name">{m.name}</span>
        <TypeExpr text={m.signature} />
        {m.returns && (
          <>
            {" → "}
            <TypeExpr text={m.returns} />
          </>
        )}
      </h4>
      <Inherited from={m.inheritedFrom} />
      <DocstringView doc={m.doc} />
    </div>
  );
}

function PropertyView({ owner, p }: { owner: string; p: ApiProperty }) {
  return (
    <div className="api-member" id={`${owner}.${p.name}`}>
      <h4 className="api-signature">
        <span className="api-signature__prefix">property </span>
        <span className="api-signature__name">{p.name}</span>
        {p.returns && (
          <>
            {": "}
            <TypeExpr text={p.returns} />
          </>
        )}
      </h4>
      <Inherited from={p.inheritedFrom} />
      <DocstringView doc={p.doc} />
    </div>
  );
}

export function ClassView({ cls, importPath }: { cls: ApiClass; importPath: string }) {
  const isEnum = cls.enumMembers.length > 0;
  const isException = cls.mro.includes("SageError") || cls.name === "SageError";
  const kind = isEnum ? "enum" : isException ? "exception" : "class";
  const fields = [...cls.fields, ...cls.inherited.fields];
  const properties = [...cls.properties, ...cls.inherited.properties];
  const methods = [...cls.methods, ...cls.inherited.methods].filter((m) => !m.name.startsWith("_") || m.name === "__init__");
  return (
    <section className="api-symbol" aria-labelledby={cls.name}>
      <h3 id={cls.name} className="api-symbol__title">
        <span className="api-symbol__kind">{kind}</span> {cls.name}
        <a className="heading-anchor" href={`#${cls.name}`} aria-label={`Link to ${cls.name}`}>
          #
        </a>
      </h3>
      <p className="api-symbol__meta">
        <code>
          from {importPath} import {cls.name}
        </code>
        {cls.bases.length > 0 && (
          <span>
            Bases:{" "}
            {cls.bases.map((b, i) => (
              <Fragment key={b}>
                {i > 0 && ", "}
                <TypeExpr text={b} />
              </Fragment>
            ))}
          </span>
        )}
      </p>
      {(cls.sageInterface || cls.sageKey || cls.itemType) && (
        <p className="api-symbol__pills">
          {cls.sageInterface && (
            <Pill pillRole="tag" size="S">{`Sage interface ${cls.sageInterface}`}</Pill>
          )}
          {cls.sageKey && <Pill pillRole="tag" size="S">{`Key ${cls.sageKey}`}</Pill>}
          {cls.itemType && <Pill pillRole="tag" size="S">{`Items ${cls.itemType}`}</Pill>}
        </p>
      )}
      <DocstringView doc={cls.doc} />

      {isEnum && (
        <div className="table-wrap" role="region" aria-label={`${cls.name} members`} tabIndex={0}>
          <table className="api-table">
            <thead>
              <tr>
                <th scope="col">Member</th>
                <th scope="col">Value</th>
                <th scope="col">Description</th>
              </tr>
            </thead>
            <tbody>
              {cls.enumMembers.map((m) => (
                <tr key={m.name}>
                  <td>
                    <code>{m.name}</code>
                  </td>
                  <td>
                    <code>{m.value}</code>
                  </td>
                  <td>
                    <InlineMarkdown text={m.doc} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {fields.length > 0 && (
        <>
          <h4 className="api-subheading">Fields (read-only)</h4>
          <FieldsTable fields={fields} owner={cls.name} />
        </>
      )}

      {!isEnum && cls.classAttributes.length > 0 && (
        <>
          <h4 className="api-subheading">Attributes</h4>
          <dl className="api-attributes">
            {cls.classAttributes.map((a) => (
              <Fragment key={a.name}>
                <dt id={`${cls.name}.${a.name}`}>
                  <code>{a.name}</code>
                  {a.annotation && (
                    <>
                      : <TypeExpr text={a.annotation} />
                    </>
                  )}
                  {a.value && <code>{` = ${a.value}`}</code>}
                </dt>
                <dd>{a.doc ? <InlineMarkdown text={a.doc} /> : null}</dd>
              </Fragment>
            ))}
          </dl>
        </>
      )}

      {properties.length > 0 && (
        <>
          <h4 className="api-subheading">Properties</h4>
          {properties.map((p) => (
            <PropertyView key={`${p.inheritedFrom ?? ""}${p.name}`} owner={cls.name} p={p} />
          ))}
        </>
      )}

      {methods.length > 0 && (
        <>
          <h4 className="api-subheading">Methods</h4>
          {methods.map((m) => (
            <MethodView key={`${m.inheritedFrom ?? ""}${m.name}`} owner={cls.name} m={m} />
          ))}
        </>
      )}
    </section>
  );
}

export function FunctionView({ fn, importPath }: { fn: ApiFunction; importPath: string }) {
  return (
    <section className="api-symbol" aria-labelledby={fn.name}>
      <h3 id={fn.name} className="api-symbol__title">
        <span className="api-symbol__kind">function</span> {fn.name}
        <a className="heading-anchor" href={`#${fn.name}`} aria-label={`Link to ${fn.name}`}>
          #
        </a>
      </h3>
      <p className="api-symbol__meta">
        <code>
          from {importPath} import {fn.name}
        </code>
      </p>
      <p className="api-signature api-signature--block">
        <span className="api-signature__name">{fn.name}</span>
        <TypeExpr text={fn.signature} />
        {fn.returns && (
          <>
            {" → "}
            <TypeExpr text={fn.returns} />
          </>
        )}
      </p>
      <DocstringView doc={fn.doc} />
    </section>
  );
}
