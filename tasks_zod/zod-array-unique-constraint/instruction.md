# Feature Request: Add `z.array().unique()` Element Uniqueness Constraint

## Repository & Scope
- **Repository:** `colinhacks/zod` (TypeScript, pinned release `v3.24.2`)
- **Primary Target File:** `/app/src/types.ts`

## Problem Statement
Schema authors frequently validate lists of IDs, tags, or configuration objects where duplicate items must be rejected. Currently `ZodArray` supports `.min()`, `.max()`, `.length()`, and `.nonempty()`, but has no built-in `.unique()` constraint.

## Public API & Behavioral Requirements
1. **Method Signature on `ZodArray<T, Cardinality>`:**
   - Add `unique(options?: { message?: string; keyFn?: (item: T["_output"]) => unknown } | string): ZodArray<T, Cardinality>`.
   - Store the uniqueness constraint in `ZodArrayDef` so chaining with `.min()`, `.max()`, `.nonempty()`, and `.optional()` preserves it.
2. **Validation Semantics:**
   - When `keyFn` is omitted, compare parsed array elements by value (using `JSON.stringify` fallback for plain objects/arrays and strict equality for primitives).
   - When `keyFn` is provided, compare elements by `keyFn(item)` so object arrays can enforce uniqueness on a specific field (e.g., `keyFn: (u) => u.id`).
   - On the first duplicate encountered at index `i`, record a `ZodIssueCode.custom` validation issue at path `[i]` with either the custom message or `"Array elements must be unique"`.
3. **Backward Compatibility:**
   - Existing `ZodArray` methods (`.min()`, `.max()`, `.length()`, `.nonempty()`, `.element`) and all existing array tests must remain 100% unchanged.

## Constraints & Verification
- Must work for primitive arrays (`string[]`, `number[]`) and object arrays with `keyFn`.
- Must preserve strict TypeScript types with zero `tsc --noEmit` errors.
