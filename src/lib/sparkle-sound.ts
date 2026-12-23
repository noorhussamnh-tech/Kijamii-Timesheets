/**
 * Whether the new year chime is muted, and remembering that choice.
 *
 * Stored per browser rather than per account. A sound is a property of where
 * you are sitting, not of who you are: the person in an open-plan room wants
 * it off on the office machine and may well be happy to have it at home, and
 * nobody should have to wait for a round trip to the database to silence a
 * noise that is already playing.
 *
 * Every access is wrapped. `localStorage` throws rather than returning null in
 * a few real situations -- Safari private browsing, a browser set to block
 * site data, an iframe with third-party storage partitioned off -- and a
 * decoration that can take the page down with it on read is a much worse
 * problem than the one it was decorating.
 *
 * The default is unmuted, which is the deliberate choice: muted-by-default
 * would mean nobody ever discovers the sound exists, and a toggle for
 * something nobody has heard is just a mystery button in the header.
 */
const STORAGE_KEY = "kijamii.sparkle.muted";

export function isSparkleMuted(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "1";
  } catch {
    return false;
  }
}

export function setSparkleMuted(muted: boolean): void {
  if (typeof window === "undefined") return;
  try {
    if (muted) window.localStorage.setItem(STORAGE_KEY, "1");
    else window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Nothing to do and nothing worth saying. The toggle still works for this
    // visit; it just will not be remembered for the next one.
  }
}
