import { afterEach, describe, expect, it } from "vitest";

import { isSparkleMuted, setSparkleMuted } from "@/lib/sparkle-sound";

/**
 * The case worth testing is not "does it remember a boolean".
 *
 * It is that a browser which refuses storage cannot take the page down. Safari
 * in private browsing, a browser set to block site data and a storage-
 * partitioned iframe all *throw* on `localStorage` rather than returning null,
 * and this module is read while the timesheet is rendering. An exception here
 * would blank the page people came to do their work on, in service of a
 * decoration.
 */
type FakeStore = {
  getItem: (k: string) => string | null;
  setItem: (k: string, v: string) => void;
  removeItem: (k: string) => void;
};

const withWindow = (localStorage: FakeStore | (() => never)) => {
  Object.defineProperty(globalThis, "window", {
    value:
      typeof localStorage === "function"
        ? {
            get localStorage(): FakeStore {
              return localStorage();
            },
          }
        : { localStorage },
    configurable: true,
    writable: true,
  });
};

const memoryStore = (): FakeStore => {
  const map = new Map<string, string>();
  return {
    getItem: (k) => map.get(k) ?? null,
    setItem: (k, v) => void map.set(k, v),
    removeItem: (k) => void map.delete(k),
  };
};

afterEach(() => {
  Reflect.deleteProperty(globalThis, "window");
});

describe("sparkle sound preference", () => {
  it("defaults to unmuted, so the sound can be discovered at all", () => {
    withWindow(memoryStore());
    expect(isSparkleMuted()).toBe(false);
  });

  it("remembers a mute, and remembers unmuting again", () => {
    withWindow(memoryStore());
    setSparkleMuted(true);
    expect(isSparkleMuted()).toBe(true);
    setSparkleMuted(false);
    expect(isSparkleMuted()).toBe(false);
  });

  it("treats a browser with no window as unmuted rather than throwing", () => {
    // This is the server render. There is no storage to consult.
    expect(isSparkleMuted()).toBe(false);
    expect(() => setSparkleMuted(true)).not.toThrow();
  });

  it("survives storage that throws, which is what private browsing does", () => {
    withWindow(() => {
      throw new DOMException("The operation is insecure.", "SecurityError");
    });
    expect(() => isSparkleMuted()).not.toThrow();
    expect(isSparkleMuted()).toBe(false);
    expect(() => setSparkleMuted(true)).not.toThrow();
  });
});
