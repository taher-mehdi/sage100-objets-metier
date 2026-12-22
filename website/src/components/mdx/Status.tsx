import Pill from "carbon-react/lib/components/pill";

export type StatusKind = "tested" | "pending" | "planned" | "unverified" | "verified";

const STATUS: Record<StatusKind, { label: string; colorVariant: "positive" | "information" | "neutral" | "warning" }> = {
  verified: { label: "Verified on Sage", colorVariant: "positive" },
  tested: { label: "Unit-tested", colorVariant: "positive" },
  pending: { label: "Awaiting Sage verification", colorVariant: "information" },
  unverified: { label: "Unverified by design", colorVariant: "warning" },
  planned: { label: "Planned", colorVariant: "neutral" },
};

/** Feature status pill. Labels are shared by the docs, home page and inventory. */
export function Status({ kind }: { kind: StatusKind }) {
  const s = STATUS[kind];
  return (
    <span className="status-pill">
      <Pill pillRole="status" colorVariant={s.colorVariant} fill={kind === "verified"}>
        {s.label}
      </Pill>
    </span>
  );
}
