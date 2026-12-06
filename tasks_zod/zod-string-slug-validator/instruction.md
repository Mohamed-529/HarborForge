# Feature Request: Add `z.string().slug()` URL-Safe Slug Validator

## Repository & Scope
- **Repository:** `colinhacks/zod` (TypeScript, pinned release `v3.24.2`)
- **Primary Target File:** `/app/src/types.ts`

## Problem Statement
Applications using Zod for content management, routing, and API resource identifiers frequently need to validate URL-safe slugs. Currently `ZodString` supports built-in string formats such as `.email()`, `.url()`, `.uuid()`, and `.cuid()`, but provides no built-in `.slug()` validator.

## Public API & Behavioral Requirements
1. **Method Signature on `ZodString`:**
   - Add `slug(message?: errorUtil.ErrMessage): ZodString` on `ZodString`.
   - Register a corresponding `{ kind: "slug"; message?: string }` check in `ZodStringCheck` and `StringValidation` (`"slug"`).
2. **Validation Semantics:**
   - A valid slug MUST match `^[a-z0-9]+(?:-[a-z0-9]+)*$`:
     - Lowercase ASCII letters (`a-z`) and digits (`0-9`) separated by single hyphens (`-`).
     - Must NOT be empty, start or end with `-`, contain consecutive hyphens (`--`), uppercase letters, underscores, or whitespace.
   - On invalid input, emit a `ZodIssueCode.invalid_string` issue with `validation: "slug"` and either the caller-supplied custom error message or the default invalid string message.
3. **Chaining & Introspection:**
   - `z.string().slug()` must compose cleanly with `.min()`, `.max()`, `.trim()`, `.optional()`, and `.default()`.
   - Existing `ZodString` validators (`.email()`, `.url()`, `.uuid()`, `.regex()`, `.min()`, `.max()`) must remain 100% backward compatible.

## Constraints & Verification
- Do not break any existing Zod string or schema tests.
- All new validation logic must be strictly typed under `tsc --noEmit` with zero TypeScript errors.
