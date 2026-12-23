/**
 * The new year chime, and whether it is muted.
 *
 * Stored per browser rather than per account. A sound is a property of where
 * you are sitting, not of who you are: the person in an open-plan room wants
 * it off on the office machine and may well be happy to have it at home, and
 * nobody should have to wait for a round trip to the database to silence a
 * noise that is already playing.
 *
 * Every storage access is wrapped. `localStorage` throws rather than returning
 * null in a few real situations -- Safari private browsing, a browser set to
 * block site data, an iframe with third-party storage partitioned off -- and a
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

/*
 * ---------------------------------------------------------------------------
 * Getting a sound out of a browser at all
 * ---------------------------------------------------------------------------
 *
 * A browser will not let a page make noise until somebody has interacted with
 * that document. An AudioContext built before then is born `suspended`, and
 * -- this is the part that is easy to miss and cost this feature its first
 * attempt -- a suspended context's `currentTime` does not advance. It sits at
 * zero. So notes scheduled against it are queued on a clock that never moves
 * and simply never play. Nothing throws, nothing warns, the glitter runs
 * perfectly and the page is silent.
 *
 * Calling `resume()` once, at that moment, does not fix it either: there is no
 * gesture to authorise it, the promise rejects, and nothing retries. `resume()`
 * has to be called while a real gesture is being handled.
 *
 * So there is one context for the whole app and it is unlocked by the first
 * pointer or key event, whenever that is. After that it stays running, which
 * is why opening the timesheet from the nav -- a click, in a document already
 * unlocked -- has sound, and why a cold load of the page usually does not.
 *
 * For that cold load there is a grace window. If the sweep fires while audio
 * is still locked, the chime is held and played on the first interaction, but
 * only if it arrives within a few seconds. A twinkle that turns up half a
 * minute later, long after the glitter has gone, is not a delight; it is a
 * noise with no cause, and the person hearing it has no idea what they did.
 */
const GRACE_MS = 6000;

/** Pentatonic, so a random draw cannot land on a sour interval. */
const NOTES = [1568, 1760, 2093, 2349, 2637, 3136, 3520, 4186] as const;

const rand = (min: number, max: number) => min + Math.random() * (max - min);

let shared: AudioContext | null = null;
let primed = false;

function audioCtor(): typeof AudioContext | undefined {
  if (typeof window === "undefined") return undefined;
  return (
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
  );
}

function context(): AudioContext | null {
  if (shared) return shared;
  const Ctor = audioCtor();
  if (!Ctor) return null;
  try {
    shared = new Ctor();
  } catch {
    return null;
  }
  return shared;
}

/**
 * Unlock audio on the first interaction with the document.
 *
 * Safe to call as often as you like; it only ever attaches once. Call it early
 * -- the whole point is that the gesture which unlocks the context may happen
 * long before anything wants to make a sound.
 */
export function primeSparkleAudio(): void {
  if (primed || typeof window === "undefined") return;
  primed = true;

  const unlock = () => {
    const ctx = context();
    void ctx?.resume().catch(() => undefined);
  };

  // `once` per event, capture so a handler that stops propagation cannot hide
  // the gesture from us, and passive because we never prevent the default.
  const opts = { once: true, capture: true, passive: true } as const;
  window.addEventListener("pointerdown", unlock, opts);
  window.addEventListener("keydown", unlock, opts);
  window.addEventListener("touchstart", unlock, opts);
}

function schedule(ctx: AudioContext): void {
  const start = ctx.currentTime + 0.04;
  for (let i = 0; i < 11; i += 1) {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.value = NOTES[Math.floor(Math.random() * NOTES.length)] ?? 2093;

    const at = start + (i / 11) * 0.95 + rand(0, 0.05);
    const peak = rand(0.012, 0.03);
    gain.gain.setValueAtTime(0.0001, at);
    gain.gain.exponentialRampToValueAtTime(peak, at + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, at + rand(0.35, 0.8));

    osc.connect(gain).connect(ctx.destination);
    osc.start(at);
    osc.stop(at + 0.9);
  }
}

/**
 * Play the chime, now if the browser will allow it and on the next
 * interaction if it will not. Returns a cleanup that cancels a pending play,
 * so navigating away does not leave a chime armed behind you.
 *
 * The context is deliberately not closed afterwards. It is shared and reused
 * for the rest of the visit: closing it would mean the next sweep starts from
 * a locked context again, which is the whole problem this is here to solve.
 */
export function playSparkleChime(): () => void {
  if (isSparkleMuted()) return () => undefined;
  const ctx = context();
  if (!ctx) return () => undefined;

  if (ctx.state === "running") {
    schedule(ctx);
    return () => undefined;
  }

  let spent = false;
  const play = () => {
    if (spent) return;
    spent = true;
    cleanup();
    // Re-check the mute: the grace window is long enough that somebody could
    // have reached for the toggle in between, and the click that silences it
    // would otherwise be the very gesture that lets it speak.
    if (isSparkleMuted()) return;
    void ctx
      .resume()
      .then(() => {
        if (ctx.state === "running") schedule(ctx);
      })
      .catch(() => undefined);
  };

  const opts = { capture: true, passive: true } as const;
  const cleanup = () => {
    window.clearTimeout(timer);
    window.removeEventListener("pointerdown", play, opts);
    window.removeEventListener("keydown", play, opts);
    window.removeEventListener("touchstart", play, opts);
  };
  const timer = window.setTimeout(() => {
    spent = true;
    cleanup();
  }, GRACE_MS);

  window.addEventListener("pointerdown", play, opts);
  window.addEventListener("keydown", play, opts);
  window.addEventListener("touchstart", play, opts);

  // It may already be resumable -- a gesture earlier in this document would
  // have unlocked it through primeSparkleAudio.
  void ctx
    .resume()
    .then(() => {
      if (!spent && ctx.state === "running") {
        spent = true;
        cleanup();
        schedule(ctx);
      }
    })
    .catch(() => undefined);

  return cleanup;
}
