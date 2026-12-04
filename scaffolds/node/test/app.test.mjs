import { test } from "node:test";
import assert from "node:assert/strict";
import { greet } from "../app.mjs";
test("greet", () => assert.equal(greet("RAR"), "Hello, RAR!"));
