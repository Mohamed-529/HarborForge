import { test, expect } from "vitest";
import { z } from "../src";

test("slug accepts valid lowercase hyphenated slugs", () => {
  const schema = z.string().slug();
  expect(schema.parse("hello-world")).toBe("hello-world");
  expect(schema.parse("harbor-forge-2026")).toBe("harbor-forge-2026");
  expect(schema.parse("a")).toBe("a");
});

test("slug rejects uppercase, spaces, underscores, and malformed hyphens", () => {
  const schema = z.string().slug();
  for (const bad of ["", "Hello-World", "hello_world", "-leading", "trailing-", "double--hyphen", "has space"]) {
    const res = schema.safeParse(bad);
    expect(res.success).toBe(false);
  }
});

test("slug supports custom error message and emits invalid_string issue", () => {
  const schema = z.string().slug("Must be a URL slug");
  const res = schema.safeParse("Bad_Slug!");
  expect(res.success).toBe(false);
  if (!res.success) {
    expect(res.error.issues[0].code).toBe("invalid_string");
    expect(res.error.issues[0].message).toBe("Must be a URL slug");
  }
});

test("slug composes cleanly with trim and min/max length constraints", () => {
  const schema = z.string().trim().min(3).max(20).slug();
  expect(schema.parse("  my-valid-slug  ")).toBe("my-valid-slug");
  expect(schema.safeParse("ab").success).toBe(false);
});
