#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/testing.py b/src/click/testing.py
--- a/src/click/testing.py
+++ b/src/click/testing.py
@@ -308,6 +308,31 @@
         return self.stderr_bytes.decode(self.runner.charset, "replace").replace(
             "\r\n", "\n"
         )
+
+    @property
+    def output_lines(self) -> list[str]:
+        """Return ``self.output`` split into individual lines without line endings."""
+        return self.output.splitlines()
+
+    def json(self, **kwargs: t.Any) -> t.Any:
+        """Parse ``self.stdout`` (or ``self.output`` if stdout is empty) as JSON.
+
+        Raises :exc:`ValueError` with exit code and output context if decoding fails.
+        """
+        import json as _json
+
+        raw = self.stdout if self.stdout.strip() else self.output
+        if not raw.strip():
+            raise ValueError(
+                f"Cannot parse JSON from empty CLI output (exit_code={self.exit_code})."
+            )
+        try:
+            return _json.loads(raw, **kwargs)
+        except _json.JSONDecodeError as exc:
+            preview = raw.strip()[:120]
+            raise ValueError(
+                f"Invalid JSON in CLI output (exit_code={self.exit_code}): {exc.msg} — {preview!r}"
+            ) from exc
 
     def __repr__(self) -> str:
         exc_str = repr(self.exception) if self.exception else "okay"
HARBOR_ORACLE_PATCH_EOF
