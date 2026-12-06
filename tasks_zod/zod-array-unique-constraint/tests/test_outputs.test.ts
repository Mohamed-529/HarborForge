import { test, expect } from "vitest";
import { z } from "../src";

test("unique accepts arrays with distinct primitive values", () => {
  const schema = z.array(z.string()).unique();
  expect(schema.parse(["a", "b", "c"])).toEqual(["a", "b", "c"]);
  expect(schema.parse([])).toEqual([]);
});

test("unique rejects duplicate primitives and reports duplicate index path", () => {
  const schema = z.array(z.number()).unique("Duplicate number");
  const res = schema.safeParse([1, 2, 3, 2]);
  expect(res.success).toBe(false);
  if (!res.success) {
    expect(res.error.issues[0].code).toBe("custom");
    expect(res.error.issues[0].message).toBe("Duplicate number");
    expect(res.error.issues[0].path).toEqual([3]);
  }
});

test("unique supports keyFn selector for object arrays", () => {
  const user = z.object({ id: z.number(), name: z.string() });
  const schema = z.array(user).unique({ keyFn: (u) => u.id, message: "Duplicate user id" });
  expect(schema.parse([{ id: 1, name: "A" }, { id: 2, name: "B" }])).toHaveLength(2);
  const bad = schema.safeParse([{ id: 1, name: "A" }, { id: 1, name: "C" }]);
  expect(bad.success).toBe(false);
});

test("unique composes with min and max length checks", () => {
  const schema = z.array(z.string()).min(2).max(4).unique();
  expect(schema.parse(["x", "y"])).toEqual(["x", "y"]);
  expect(schema.safeParse(["x"]).success).toBe(false);
  expect(schema.safeParse(["x", "x"]).success).toBe(false);
});
