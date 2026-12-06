#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -357,6 +357,7 @@
         allow_interspersed_args: bool | None = None,
         ignore_unknown_options: bool | None = None,
         help_option_names: list[str] | None = None,
+        help_json_option_names: cabc.Sequence[str] | None = None,
         token_normalize_func: t.Callable[[str], str] | None = None,
         color: bool | None = None,
         show_default: bool | None = None,
@@ -463,6 +464,14 @@
         #: The names for the help options.
         self.help_option_names = help_option_names
 
+        if help_json_option_names is None:
+            if parent is not None:
+                help_json_option_names = parent.help_json_option_names
+            else:
+                help_json_option_names = ()
+
+        self.help_json_option_names: tuple[str, ...] = tuple(help_json_option_names)
+
         if token_normalize_func is None and parent is not None:
             token_normalize_func = parent.token_normalize_func
 
@@ -1073,6 +1082,7 @@
         self.short_help = short_help
         self.add_help_option = add_help_option
         self._help_option = None
+        self._help_json_option: Option | None = None
         self.no_args_is_help = no_args_is_help
         self.hidden = hidden
         self.deprecated = deprecated
@@ -1106,6 +1116,11 @@
 
         if help_option is not None:
             params = [*params, help_option]
+
+        help_json_option = self.get_help_json_option(ctx)
+
+        if help_json_option is not None:
+            params = [*params, help_json_option]
 
         if __debug__:
             import warnings
@@ -1223,6 +1238,28 @@
             self._help_option = self.params.pop()  # type: ignore[assignment]
 
         return self._help_option
+
+    def get_help_json_option_names(self, ctx: Context) -> list[str]:
+        """Returns the names for the JSON help option, omitting colliding names."""
+        all_names = dict.fromkeys(ctx.help_json_option_names)
+        for param in self.params:
+            for name in (*param.opts, *param.secondary_opts):
+                all_names.pop(name, None)
+        return list(all_names)
+
+    def get_help_json_option(self, ctx: Context) -> Option | None:
+        """Returns the eager ``--help-json`` option object when configured on Context."""
+        names = self.get_help_json_option_names(ctx)
+        if not names or not self.add_help_option:
+            return None
+
+        if self._help_json_option is None:
+            from .decorators import help_json_option
+
+            help_json_option(*names, "_click_default_help_json")(self)
+            self._help_json_option = self.params.pop()  # type: ignore[assignment]
+
+        return self._help_json_option
 
     def make_parser(self, ctx: Context) -> _OptionParser:
         """Creates the underlying option parser for this command."""
diff --git a/src/click/decorators.py b/src/click/decorators.py
--- a/src/click/decorators.py
+++ b/src/click/decorators.py
@@ -623,3 +623,23 @@
     kwargs.setdefault("callback", show_help)
 
     return option(*param_decls, **kwargs)
+
+
+def help_json_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]:
+    """Pre-configured eager option that prints ``ctx.to_info_dict()`` as JSON and exits."""
+    import json
+
+    def show_help_json(ctx: Context, param: Parameter, value: bool) -> None:
+        if value and not ctx.resilient_parsing:
+            echo(json.dumps(ctx.to_info_dict(), indent=2, default=str), color=ctx.color)
+            ctx.exit()
+
+    if not param_decls:
+        param_decls = ("--help-json",)
+
+    kwargs.setdefault("is_flag", True)
+    kwargs.setdefault("expose_value", False)
+    kwargs.setdefault("is_eager", True)
+    kwargs.setdefault("help", _("Show the help as JSON and exit."))
+    kwargs.setdefault("callback", show_help_json)
+    return option(*param_decls, **kwargs)
HARBOR_ORACLE_PATCH_EOF
