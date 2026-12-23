import { describe, expect, it } from "vitest";

import { isFestiveWindow } from "@/components/FestiveGreeting";

/**
 * Local-time constructors, not ISO strings: `new Date("2026-12-25")` parses as
 * UTC and lands on the 24th in the Americas, which is exactly the off-by-one
 * a window like this invites.
 */
const on = (y: number, m: number, d: number) => new Date(y, m - 1, d, 12, 0, 0);

describe("isFestiveWindow", () => {
  it("covers 23 December to 2 January", () => {
    expect(isFestiveWindow(on(2026, 12, 23))).toBe(true);
    expect(isFestiveWindow(on(2026, 12, 25))).toBe(true);
    expect(isFestiveWindow(on(2026, 12, 31))).toBe(true);
    expect(isFestiveWindow(on(2027, 1, 1))).toBe(true);
    expect(isFestiveWindow(on(2027, 1, 2))).toBe(true);
  });

  it("is closed on the days either side", () => {
    expect(isFestiveWindow(on(2026, 12, 22))).toBe(false);
    expect(isFestiveWindow(on(2027, 1, 3))).toBe(false);
  });

  it("is closed for the rest of the year", () => {
    for (const month of [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]) {
      expect(isFestiveWindow(on(2027, month, 15))).toBe(false);
    }
  });
});
