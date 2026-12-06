#!/bin/bash
set -euo pipefail

cd /app

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -1047,6 +1047,7 @@
         no_args_is_help: bool = False,
         hidden: bool = False,
         deprecated: bool | str = False,
+        aliases: cabc.Sequence[str] = (),
     ) -> None:
         #: the name the command thinks it has.  Upon registering a command
         #: on a :class:`Group` the group will default the command name
@@ -1076,6 +1077,7 @@
         self.no_args_is_help = no_args_is_help
         self.hidden = hidden
         self.deprecated = deprecated
+        self.aliases: tuple[str, ...] = tuple(aliases)
 
     def to_info_dict(self, ctx: Context) -> dict[str, t.Any]:
         return {
@@ -1086,6 +1088,7 @@
             "short_help": self.short_help,
             "hidden": self.hidden,
             "deprecated": self.deprecated,
+            **({"aliases": list(self.aliases)} if self.aliases else {}),
         }
 
     def __repr__(self) -> str:
@@ -1960,7 +1963,12 @@
         """Given a context and a command name, this returns a :class:`Command`
         object if it exists or returns ``None``.
         """
-        return self.commands.get(cmd_name)
+        if cmd_name in self.commands:
+            return self.commands[cmd_name]
+        for cmd in self.commands.values():
+            if cmd_name in cmd.aliases:
+                return cmd
+        return None
 
     def list_commands(self, ctx: Context) -> list[str]:
         """Returns a list of subcommand names in the order they should appear."""
@@ -1992,12 +2000,21 @@
 
         # allow for 3 times the default spacing
         if len(commands):
-            limit = formatter.width - 6 - max(len(cmd[0]) for cmd in commands)
+            display_items = [
+                (
+                    f"{subcommand} ({', '.join(cmd.aliases)})"
+                    if cmd.aliases
+                    else subcommand,
+                    cmd,
+                )
+                for subcommand, cmd in commands
+            ]
+            limit = formatter.width - 6 - max(len(item[0]) for item in display_items)
 
             rows = []
-            for subcommand, cmd in commands:
+            for label, cmd in display_items:
                 help = cmd.get_short_help_str(limit)
-                rows.append((subcommand, help))
+                rows.append((label, help))
 
             if rows:
                 with formatter.section(_("Commands")):
@@ -2109,7 +2126,8 @@
             if _split_opt(cmd_name)[0]:
                 self.parse_args(ctx, args)
             raise NoSuchCommand(cmd_name, possibilities=self.commands, ctx=ctx)
-        return cmd_name if cmd else None, cmd, args[1:]
+        resolved_name = (cmd.name or cmd_name) if cmd is not None else None
+        return resolved_name, cmd, args[1:]
 
     def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]:
         """Return a list of completions for the incomplete value. Looks
HARBOR_ORACLE_PATCH_EOF
