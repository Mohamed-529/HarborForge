#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/__init__.py b/src/click/__init__.py
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -63,6 +63,7 @@
 from .types import IntRange as IntRange
 from .types import ParamType as ParamType
 from .types import Path as Path
+from .types import RegexParamType as RegexParamType
 from .types import STRING as STRING
 from .types import Tuple as Tuple
 from .types import UNPROCESSED as UNPROCESSED
diff --git a/src/click/types.py b/src/click/types.py
--- a/src/click/types.py
+++ b/src/click/types.py
@@ -4,6 +4,7 @@
 import collections.abc as cabc
 import enum
 import os
+import re
 import stat
 import sys
 import typing as t
@@ -883,6 +884,62 @@
 
     def __repr__(self) -> str:
         return "BOOL"
+
+
+class RegexParamType(ParamType[str]):
+    """The regex type validates string inputs against a regular expression.
+
+    :param pattern: A regex pattern string or pre-compiled :class:`re.Pattern`.
+    :param flags: Optional ``re`` flags used when compiling a string pattern.
+    :param fullmatch: If ``True`` (default), the entire value must match the
+        pattern via :func:`re.fullmatch`; otherwise :func:`re.search` is used.
+    :param error_message: Optional custom failure message shown on mismatch.
+    """
+
+    name = "regex"
+
+    def __init__(
+        self,
+        pattern: str | re.Pattern[str],
+        flags: int = 0,
+        fullmatch: bool = True,
+        error_message: str | None = None,
+    ) -> None:
+        if isinstance(pattern, re.Pattern):
+            self.pattern = pattern
+        else:
+            self.pattern = re.compile(pattern, flags)
+        self.fullmatch = fullmatch
+        self.error_message = error_message
+
+    def to_info_dict(self) -> dict[str, t.Any]:
+        info_dict = super().to_info_dict()
+        info_dict.update(
+            pattern=self.pattern.pattern,
+            flags=self.pattern.flags,
+            fullmatch=self.fullmatch,
+        )
+        return info_dict
+
+    def get_metavar(self, param: Parameter, ctx: Context) -> str | None:
+        return f"REGEX({self.pattern.pattern})"
+
+    def convert(
+        self, value: t.Any, param: Parameter | None, ctx: Context | None
+    ) -> str:
+        text = str(value)
+        matcher = self.pattern.fullmatch if self.fullmatch else self.pattern.search
+        if matcher(text) is None:
+            msg = (
+                self.error_message
+                if self.error_message is not None
+                else f"{text!r} does not match pattern {self.pattern.pattern!r}."
+            )
+            self.fail(msg, param, ctx)
+        return text
+
+    def __repr__(self) -> str:
+        return f"RegexParamType({self.pattern.pattern!r})"
 
 
 class UUIDParameterType(ParamType[uuid.UUID]):
HARBOR_ORACLE_PATCH_EOF
