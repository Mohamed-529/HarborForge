#!/usr/bin/env bash
set -euo pipefail
cd /app

node - <<'NODE_EOF'
const fs = require("fs");
const path = "/app/src/types.ts";
let src = fs.readFileSync(path, "utf8");

if (!src.includes('kind: "slug"')) {
  src = src.replace(
    '  | { kind: "email"; message?: string }',
    '  | { kind: "email"; message?: string }\n  | { kind: "slug"; message?: string }'
  );
  src = src.replace(
    'const emailRegex =',
    'const slugRegex = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;\nconst emailRegex ='
  );
  src = src.replace(
    '      } else if (check.kind === "email") {',
    `      } else if (check.kind === "slug") {
        if (!slugRegex.test(input.data)) {
          ctx = this._getOrReturnCtx(input, ctx);
          addIssueToContext(ctx, {
            validation: "slug" as any,
            code: ZodIssueCode.invalid_string,
            message: check.message,
          });
          status.dirty();
        }
      } else if (check.kind === "email") {`
  );
  src = src.replace(
    '  email(message?: errorUtil.ErrMessage) {',
    `  slug(message?: errorUtil.ErrMessage) {
    return this._addCheck({ kind: "slug", ...errorUtil.errToObj(message) });
  }

  email(message?: errorUtil.ErrMessage) {`
  );
  fs.writeFileSync(path, src, "utf8");
}
NODE_EOF
