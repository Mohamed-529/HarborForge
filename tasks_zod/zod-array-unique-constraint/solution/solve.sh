#!/usr/bin/env bash
set -euo pipefail
cd /app

node - <<'NODE_EOF'
const fs = require("fs");
const path = "/app/src/types.ts";
let src = fs.readFileSync(path, "utf8");

if (!src.includes("uniqueCheck?:")) {
  src = src.replace(
    "  exactLength: { value: number; message?: string } | null;",
    "  exactLength: { value: number; message?: string } | null;\n  uniqueCheck?: { message?: string; keyFn?: (item: any) => unknown } | null;"
  );
  src = src.replace(
    "    if (def.exactLength !== null) {",
    `    if (def.uniqueCheck) {
      const seen = new Set<unknown>();
      for (let i = 0; i < ctx.data.length; i++) {
        const rawItem = ctx.data[i];
        const key = def.uniqueCheck.keyFn
          ? def.uniqueCheck.keyFn(rawItem)
          : typeof rawItem === "object" && rawItem !== null
            ? JSON.stringify(rawItem)
            : rawItem;
        if (seen.has(key)) {
          addIssueToContext(ctx, {
            code: ZodIssueCode.custom,
            path: [i],
            message: def.uniqueCheck.message ?? "Array elements must be unique",
          });
          status.dirty();
        } else {
          seen.add(key);
        }
      }
    }

    if (def.exactLength !== null) {`
  );
  src = src.replace(
    "  nonempty(message?: errorUtil.ErrMessage): ZodArray<T, \"atleastone\"> {",
    `  unique(
    options?: { message?: string; keyFn?: (item: T["_output"]) => unknown } | string
  ): ZodArray<T, Cardinality> {
    const normalized =
      typeof options === "string"
        ? { message: options }
        : options ?? {};
    return new ZodArray({
      ...this._def,
      uniqueCheck: normalized,
    });
  }

  nonempty(message?: errorUtil.ErrMessage): ZodArray<T, "atleastone"> {`
  );
  fs.writeFileSync(path, src, "utf8");
}
NODE_EOF
