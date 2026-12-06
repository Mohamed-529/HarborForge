#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -1384,6 +1384,39 @@
             if value is UNSET:
                 ctx.params[name] = None
 
+        if not ctx.resilient_parsing:
+            all_params = self.get_params(ctx)
+            params_by_name = {p.name: p for p in all_params if p.name is not None}
+            for param in all_params:
+                if (
+                    isinstance(param, Option)
+                    and param.requires_options
+                    and param.name is not None
+                    and ctx.get_parameter_source(param.name) == ParameterSource.COMMANDLINE
+                ):
+                    missing_deps: list[str] = []
+                    for dep_name in param.requires_options:
+                        dep_src = ctx.get_parameter_source(dep_name)
+                        dep_val = ctx.params.get(dep_name)
+                        if dep_src not in (
+                            ParameterSource.COMMANDLINE,
+                            ParameterSource.ENVIRONMENT,
+                        ) and not dep_val:
+                            dep_param = params_by_name.get(dep_name)
+                            label = (
+                                dep_param.opts[0]
+                                if dep_param is not None and dep_param.opts
+                                else dep_name
+                            )
+                            missing_deps.append(label)
+                    if missing_deps:
+                        opt_label = param.opts[0] if param.opts else param.name
+                        deps_fmt = ", ".join(f"'{d}'" for d in missing_deps)
+                        raise UsageError(
+                            f"Option '{opt_label}' requires {deps_fmt} to also be provided.",
+                            ctx=ctx,
+                        )
+
         if args and not ctx.allow_extra_args and not ctx.resilient_parsing:
             ctx.fail(
                 ngettext(
@@ -2999,6 +3032,7 @@
         show_choices: bool = True,
         show_envvar: bool = False,
         deprecated: bool | str = False,
+        requires_options: cabc.Sequence[str] = (),
         **attrs: t.Any,
     ) -> None:
         super().__init__(
@@ -3053,6 +3087,11 @@
         self.show_default = show_default
         self.show_choices = show_choices
         self.show_envvar = show_envvar
+        self.requires_options: tuple[str, ...] = (
+            (requires_options,)
+            if isinstance(requires_options, str)
+            else tuple(requires_options)
+        )
 
         # Phase 5: validate. Raises on illegal kwarg combinations.
         self._validate(prompt, deprecated)
@@ -3217,6 +3256,8 @@
             count=self.count,
             hidden=self.hidden,
         )
+        if self.requires_options:
+            info_dict["requires_options"] = list(self.requires_options)
         return info_dict
 
     def get_default(
@@ -3413,6 +3454,10 @@
             extra_items.append(extra["range"])
         if "required" in extra:
             extra_items.append(_(extra["required"]))
+        if "requires_options" in extra:
+            extra_items.append(
+                _("requires: {deps}").format(deps=", ".join(extra["requires_options"]))
+            )
 
         if extra_items:
             extra_str = "; ".join(extra_items)
@@ -3501,6 +3546,9 @@
         if self.required:
             extra["required"] = "required"
 
+        if self.requires_options:
+            extra["requires_options"] = self.requires_options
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
+    requires_options: tuple[str, ...]
HARBOR_ORACLE_PATCH_EOF
