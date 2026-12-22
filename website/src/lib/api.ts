/**
 * Typed access to `src/generated/api.json`, produced from the Python source by
 * `scripts/extract_api.py`. Safe to import from client and server code.
 */
import apiJson from "@/generated/api.json";
import groupsJson from "@/config/reference-groups.json";

export interface DocBlock {
  type: "p" | "code";
  text: string;
}
export interface DocSection {
  title: string;
  note: string;
  blocks: DocBlock[];
  items: { name: string; text: string }[];
}
export interface Docstring {
  summary: string;
  body: DocBlock[];
  sections: DocSection[];
}
export interface ApiField {
  name: string;
  sageName: string;
  kind: string;
  pythonType: string;
  target: string | null;
  doc: string;
  documentedWritable: boolean;
  inheritedFrom?: string;
}
export interface ApiProperty {
  name: string;
  returns: string | null;
  doc: Docstring;
  inheritedFrom?: string;
}
export interface ApiMethod {
  name: string;
  kind: "method" | "classmethod" | "staticmethod";
  signature: string;
  returns: string | null;
  doc: Docstring;
  inheritedFrom?: string;
}
export interface ApiClass {
  name: string;
  module: string;
  bases: string[];
  doc: Docstring;
  sageInterface: string | null;
  sageKey: string | null;
  itemType: string | null;
  fields: ApiField[];
  properties: ApiProperty[];
  methods: ApiMethod[];
  classAttributes: { name: string; annotation: string | null; value: string | null; doc: string }[];
  enumMembers: { name: string; value: string; doc: string }[];
  mro: string[];
  inherited: { fields: ApiField[]; properties: ApiProperty[]; methods: ApiMethod[] };
}
export interface ApiFunction {
  name: string;
  signature: string;
  returns: string | null;
  doc: Docstring;
}
export interface ApiConstant {
  name: string;
  value: string;
  doc: string;
}
export interface ApiModule {
  name: string;
  path: string;
  doc: Docstring;
  all: string[] | null;
  classes: ApiClass[];
  functions: ApiFunction[];
  constants: ApiConstant[];
}
export interface ApiData {
  package: string;
  distribution: string;
  version: string;
  source: string;
  modules: ApiModule[];
  cli: { program: string; commands: { name: string; help: string; options: { flag: string; help: string }[] }[] };
}
export interface ReferenceGroup {
  slug: string;
  title: string;
  description: string;
  modules: string[];
}

export const api = apiJson as unknown as ApiData;
export const referenceGroups = groupsJson as ReferenceGroup[];

export function getModule(name: string): ApiModule | undefined {
  return api.modules.find((m) => m.name === name);
}

export function getGroup(slug: string): ReferenceGroup | undefined {
  return referenceGroups.find((g) => g.slug === slug);
}

/** Map of public symbol name → reference URL (classes, functions, constants). */
let symbolIndex: Map<string, string> | null = null;

export function symbolHref(name: string): string | undefined {
  if (!symbolIndex) {
    symbolIndex = new Map();
    for (const group of referenceGroups) {
      for (const moduleName of group.modules) {
        const mod = getModule(moduleName);
        if (!mod) continue;
        for (const c of mod.classes) if (!symbolIndex.has(c.name)) symbolIndex.set(c.name, `/reference/${group.slug}#${c.name}`);
        for (const f of mod.functions) if (!symbolIndex.has(f.name)) symbolIndex.set(f.name, `/reference/${group.slug}#${f.name}`);
        for (const k of mod.constants) if (!symbolIndex.has(k.name)) symbolIndex.set(k.name, `/reference/${group.slug}#${k.name}`);
      }
    }
  }
  return symbolIndex.get(name);
}

export function stats() {
  let classes = 0;
  let functions = 0;
  let fields = 0;
  for (const m of api.modules) {
    classes += m.classes.length;
    functions += m.functions.length;
    for (const c of m.classes) fields += c.fields.length;
  }
  return { classes, functions, fields };
}

/** Top-level names importable with `from sage100 import …`. */
export function topLevelExports(): string[] {
  return getModule("sage100")?.all ?? [];
}

/** Shortest public import path for a symbol: the shallowest module whose `__all__` re-exports it. */
export function importPathOf(name: string, definedIn: string): string {
  const candidates = api.modules
    .filter((m) => m.all?.includes(name))
    .map((m) => m.name)
    .sort((a, b) => a.split(".").length - b.split(".").length);
  return candidates[0] ?? definedIn;
}

/** Plain object version of the symbol index, to pass to client components as props. */
export function symbolMap(): Record<string, string> {
  symbolHref("");
  return Object.fromEntries(symbolIndex ?? []);
}

/** Sidebar of the API reference section. */
export function referenceNav(): { title: string; items: { title: string; href: string }[] }[] {
  return [
    { title: "API reference", items: [{ title: "Overview", href: "/reference" }] },
    { title: "Modules", items: referenceGroups.map((g) => ({ title: g.title, href: `/reference/${g.slug}` })) },
  ];
}
