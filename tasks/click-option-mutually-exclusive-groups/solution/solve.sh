#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -1384,6 +1384,27 @@
             if value is UNSET:
                 ctx.params[name] = None
 
+        if not ctx.resilient_parsing:
+            seen_exclusive: dict[str, list[Option]] = {}
+            for param in self.get_params(ctx):
+                if (
+                    isinstance(param, Option)
+                    and param.exclusive_group is not None
+                    and param.name is not None
+                    and ctx.get_parameter_source(param.name) == ParameterSource.COMMANDLINE
+                ):
+                    seen_exclusive.setdefault(param.exclusive_group, []).append(param)
+            for group_name, group_opts in seen_exclusive.items():
+                if len(group_opts) > 1:
+                    opt_names = " and ".join(
+                        f"'{o.opts[0] if o.opts else o.name}'" for o in group_opts
+                    )
+                    raise UsageError(
+                        f"Illegal usage: options {opt_names} in mutually exclusive "
+                        f"group '{group_name}' cannot be used together.",
+                        ctx=ctx,
+                    )
+
         if args and not ctx.allow_extra_args and not ctx.resilient_parsing:
             ctx.fail(
                 ngettext(
@@ -2999,6 +3020,7 @@
         show_choices: bool = True,
         show_envvar: bool = False,
         deprecated: bool | str = False,
+        exclusive_group: str | None = None,
         **attrs: t.Any,
     ) -> None:
         super().__init__(
@@ -3053,6 +3075,7 @@
         self.show_default = show_default
         self.show_choices = show_choices
         self.show_envvar = show_envvar
+        self.exclusive_group = exclusive_group
 
         # Phase 5: validate. Raises on illegal kwarg combinations.
         self._validate(prompt, deprecated)
@@ -3217,6 +3240,8 @@
             count=self.count,
             hidden=self.hidden,
         )
+        if self.exclusive_group is not None:
+            info_dict["exclusive_group"] = self.exclusive_group
         return info_dict
 
     def get_default(
@@ -3413,6 +3438,10 @@
             extra_items.append(extra["range"])
         if "required" in extra:
             extra_items.append(_(extra["required"]))
+        if "exclusive_group" in extra:
+            extra_items.append(
+                _("exclusive: {group}").format(group=extra["exclusive_group"])
+            )
 
         if extra_items:
             extra_str = "; ".join(extra_items)
@@ -3501,6 +3530,9 @@
         if self.required:
             extra["required"] = "required"
 
+        if self.exclusive_group is not None:
+            extra["exclusive_group"] = self.exclusive_group
+
         return extra
 
     def prompt_for_value(self, ctx: Context) -> t.Any:
diff --git a/src/click/types.py b/src/click/types.py
--- a/src/click/types.py
+++ b/src/click/types.py
@@ -1435,3 +1435,4 @@
     default: str
     range: str
     required: str
+    exclusive_group: str
HARBOR_ORACLE_PATCH_EOF
