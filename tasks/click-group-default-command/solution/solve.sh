#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -1738,6 +1738,7 @@
         subcommand_metavar: str | None = None,
         chain: bool = False,
         result_callback: t.Callable[..., t.Any] | None = None,
+        default_command: str | None = None,
         **kwargs: t.Any,
     ) -> None:
         super().__init__(name, **kwargs)
@@ -1750,8 +1751,9 @@
         #: The registered subcommands by their exported names.
         self.commands = commands
 
+        self.default_command = default_command
         if no_args_is_help is None:
-            no_args_is_help = not invoke_without_command
+            no_args_is_help = not invoke_without_command and default_command is None
 
         self.no_args_is_help = no_args_is_help
         self.invoke_without_command = invoke_without_command
@@ -1798,6 +1800,8 @@
                 commands[name] = command.to_info_dict(sub_ctx)
 
         info_dict.update(commands=commands, chain=self.chain)
+        if self.default_command is not None:
+            info_dict["default_command"] = self.default_command
         return info_dict
 
     def add_command(self, cmd: Command, name: str | None = None) -> None:
@@ -2024,14 +2028,17 @@
             return value
 
         if not ctx._protected_args:
-            if self.invoke_without_command:
+            if self.default_command is not None:
+                ctx._protected_args = [self.default_command]
+            elif self.invoke_without_command:
                 # No subcommand was invoked, so the result callback is
                 # invoked with the group return value for regular
                 # groups, or an empty list for chained groups.
                 with ctx:
                     rv = super().invoke(ctx)
                     return _process_result([] if self.chain else rv)
-            ctx.fail(_("Missing command."))
+            else:
+                ctx.fail(_("Missing command."))
 
         # Fetch args back out
         args = [*ctx._protected_args, *ctx.args]
@@ -2106,6 +2113,10 @@
         # resolve things like --help which now should go to the main
         # place.
         if cmd is None and not ctx.resilient_parsing:
+            if self.default_command is not None and cmd_name != self.default_command:
+                default_cmd = self.get_command(ctx, self.default_command)
+                if default_cmd is not None:
+                    return self.default_command, default_cmd, args
             if _split_opt(cmd_name)[0]:
                 self.parse_args(ctx, args)
             raise NoSuchCommand(cmd_name, possibilities=self.commands, ctx=ctx)
HARBOR_ORACLE_PATCH_EOF
