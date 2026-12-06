#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -104,20 +104,34 @@
     echo(_("Aborted!"), file=sys.stderr)
 
 
-def _format_deprecated_label(deprecated: bool | str) -> str:
+def _format_deprecated_label(
+    deprecated: bool | str, replacement: str | None = None
+) -> str:
     """Return the parenthesized deprecation label shown in help text."""
     label = _("deprecated").upper()
+    parts: list[str] = []
     if isinstance(deprecated, str):
-        return f"({label}: {deprecated})"
+        parts.append(deprecated)
+    if replacement:
+        parts.append(f"Use {replacement!r} instead.")
+    if parts:
+        return f"({label}: {' '.join(parts)})"
     return f"({label})"
 
 
-def _format_deprecated_suffix(deprecated: bool | str) -> str:
+def _format_deprecated_suffix(
+    deprecated: bool | str, replacement: str | None = None
+) -> str:
     """Return the trailing reason for a ``DeprecationWarning`` message,
     prefixed with a space, or an empty string when no reason was given.
     """
+    parts: list[str] = []
     if isinstance(deprecated, str):
-        return f" {deprecated}"
+        parts.append(deprecated)
+    if replacement:
+        parts.append(f"Use {replacement!r} instead.")
+    if parts:
+        return f" {' '.join(parts)}"
     return ""
 
 
@@ -1047,6 +1061,7 @@
         no_args_is_help: bool = False,
         hidden: bool = False,
         deprecated: bool | str = False,
+        replacement: str | None = None,
     ) -> None:
         #: the name the command thinks it has.  Upon registering a command
         #: on a :class:`Group` the group will default the command name
@@ -1076,6 +1091,7 @@
         self.no_args_is_help = no_args_is_help
         self.hidden = hidden
         self.deprecated = deprecated
+        self.replacement = replacement
 
     def to_info_dict(self, ctx: Context) -> dict[str, t.Any]:
         return {
@@ -1086,6 +1102,7 @@
             "short_help": self.short_help,
             "hidden": self.hidden,
             "deprecated": self.deprecated,
+            **({"replacement": self.replacement} if self.replacement is not None else {}),
         }
 
     def __repr__(self) -> str:
@@ -1252,7 +1269,7 @@
             text = ""
 
         if self.deprecated:
-            text = f"{text} {_format_deprecated_label(self.deprecated)}"
+            text = f"{text} {_format_deprecated_label(self.deprecated, self.replacement)}"
 
         return text.strip()
 
@@ -1284,7 +1301,7 @@
             text = ""
 
         if self.deprecated:
-            label = _format_deprecated_label(self.deprecated)
+            label = _format_deprecated_label(self.deprecated, self.replacement)
             text = f"{text} {label}" if text else label
 
         if text:
@@ -1406,7 +1423,7 @@
                 "DeprecationWarning: The command {name!r} is deprecated.{extra_message}"
             ).format(
                 name=self.name,
-                extra_message=_format_deprecated_suffix(self.deprecated),
+                extra_message=_format_deprecated_suffix(self.deprecated, self.replacement),
             )
             echo(style(message, fg="red"), err=True)
 
@@ -2352,6 +2369,7 @@
         | None = None,
         deprecated: bool | str = False,
         help: str | None = None,
+        replacement: str | None = None,
     ) -> None:
         self.name, self.opts, self.secondary_opts = self._parse_decls(
             param_decls or (), expose_value
@@ -2382,12 +2400,13 @@
         self.envvar = envvar
         self._custom_shell_complete = shell_complete
         self.deprecated = deprecated
+        self.replacement = replacement
 
         if help:
             help = inspect.cleandoc(help)
 
         if deprecated:
-            label = _format_deprecated_label(deprecated)
+            label = _format_deprecated_label(deprecated, replacement)
             help = f"{help} {label}" if help else label
 
         self.help = help
@@ -2438,6 +2457,7 @@
             "default": self._hide_unset(self.default),
             "envvar": self.envvar,
             "help": self.help,
+            **({"replacement": self.replacement} if self.replacement is not None else {}),
         }
 
     def __repr__(self) -> str:
@@ -2802,7 +2822,7 @@
                 ).format(
                     param_type=self.param_type_name,
                     name=self.human_readable_name,
-                    extra_message=_format_deprecated_suffix(self.deprecated),
+                    extra_message=_format_deprecated_suffix(self.deprecated, self.replacement),
                 )
                 echo(style(message, fg="red"), err=True)
 
HARBOR_ORACLE_PATCH_EOF
