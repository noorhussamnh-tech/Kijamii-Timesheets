import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";

/**
 * The festive greeting for the days around the new year, on the sign-in page
 * and again on the timesheet itself.
 *
 * It is the season, not a verdict on anybody's month: everyone who opens the
 * timesheet gets it, whatever `BehindMeme` has to say underneath. The two are
 * deliberately unconnected.
 *
 * It is the one piece of this that is allowed to make noise on purpose, and
 * that is the whole difficulty: **a browser will not autoplay audio before the
 * page has been interacted with.** A sign-in page is, by definition, the one
 * place where nobody has interacted with anything yet.
 *
 * There is no trick that defeats that, and anything calling itself one is
 * either a muted video somebody mislabelled or a bug waiting to be closed. So
 * this does the only honest thing: it starts unmuted, and if the browser
 * refuses -- which it usually will on a cold load -- it falls back to playing
 * muted and unmutes itself the moment anybody clicks, taps or types. In
 * practice people land on this page and click something, and that is when the
 * sound arrives. The speaker badge says which state it is in, so nobody is
 * left wondering whether their machine is broken.
 *
 * It never blocks the page. The backdrop carries `pointer-events: none` and
 * only the card itself is interactive, so the Google button -- or, on the
 * timesheet, the grid -- stays usable the entire time. Somebody who just wants
 * to get their hours in is never made to sit through a greeting first. It closes on its own when the clip
 * ends, on a click anywhere on it, and on Escape.
 *
 * Shown once per visit, not once per render, and nothing at all outside its
 * window or when the viewer has asked for reduced motion.
 *
 * The window opened on the 23rd rather than the 25th so it could be shown to
 * people the day it was built. It still closes on 2 January.
 */

/**
 * Marks the greeting's card in the DOM so other centre-screen things can tell
 * it is up and stay out of its way. `BehindMeme` is the one that cares.
 */
export const GREETING_ID = "festive-greeting";

/** Whether the greeting is on screen right now. */
export function greetingOnScreen(): boolean {
  if (typeof document === "undefined") return false;
  return document.getElementById(GREETING_ID) !== null;
}

/** 23 December to 2 January, inclusive, in the viewer's own local time. */
export function isFestiveWindow(now: Date = new Date()): boolean {
  const month = now.getMonth(); // 0-indexed: 11 is December, 0 is January
  const day = now.getDate();
  if (month === 11 && day >= 23) return true;
  if (month === 0 && day <= 2) return true;
  return false;
}

export function FestiveGreeting() {
  const [show, setShow] = useState(false);
  const [muted, setMuted] = useState(true);
  const video = useRef<HTMLVideoElement | null>(null);

  // Both of these are browser facts, so they are read after mount: the server
  // has neither a clock in the viewer's zone nor a motion preference, and
  // guessing either would make the markup disagree with itself.
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!isFestiveWindow()) return;
    setShow(true);
  }, []);

  useEffect(() => {
    if (!show) return;
    const el = video.current;
    if (!el) return;

    /*
     * Try with sound first. If the browser refuses -- it nearly always will,
     * since nobody has touched the page yet -- drop to muted so the clip at
     * least plays, and arm the first gesture to turn the sound on.
     */
    el.muted = false;
    setMuted(false);
    void el.play().catch(() => {
      el.muted = true;
      setMuted(true);
      void el.play().catch(() => undefined);
    });

    const unmute = () => {
      const node = video.current;
      if (!node) return;
      node.muted = false;
      setMuted(false);
      void node.play().catch(() => undefined);
    };
    const opts = { once: true, capture: true, passive: true } as const;
    window.addEventListener("pointerdown", unmute, opts);
    window.addEventListener("keydown", unmute, opts);
    window.addEventListener("touchstart", unmute, opts);

    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setShow(false);
    };
    window.addEventListener("keydown", onKey);

    return () => {
      window.removeEventListener("pointerdown", unmute, opts);
      window.removeEventListener("keydown", unmute, opts);
      window.removeEventListener("touchstart", unmute, opts);
      window.removeEventListener("keydown", onKey);
    };
  }, [show]);

  if (!show) return null;

  return (
    // The backdrop exists to centre the card and nothing else. It must not eat
    // clicks: signing in has to stay possible while this is on screen.
    <div
      id={GREETING_ID}
      className="pointer-events-none fixed inset-0 z-[80] grid place-items-center p-4"
    >
      <div className="pointer-events-auto relative w-[240px] overflow-hidden rounded-2xl border border-white/15 shadow-[var(--shadow-raised)]">
        <video
          ref={video}
          src="/login-festive.mp4"
          autoPlay
          playsInline
          onEnded={() => setShow(false)}
          className="block h-auto w-full"
        />
        <button
          type="button"
          onClick={() => setShow(false)}
          aria-label="Close the greeting"
          className="absolute top-2 right-2 grid size-7 place-items-center rounded-full bg-black/55 text-white backdrop-blur transition-colors hover:bg-black/75"
        >
          <X className="size-3.5" />
        </button>
        {muted && (
          <p className="absolute right-2 bottom-2 left-2 rounded-md bg-black/55 px-2 py-1 text-center text-[11px] font-semibold text-white backdrop-blur">
            Click anywhere for sound
          </p>
        )}
      </div>
    </div>
  );
}
