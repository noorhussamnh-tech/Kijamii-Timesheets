import { useEffect, useRef, useState } from "react";

import { behindState, type BehindTier } from "@/lib/domain/behind";
import type { MonthCoverage } from "@/lib/domain/coverage";

/**
 * A picture for a month that has got away from somebody.
 *
 * This page has a standing rule that it never scolds -- `daily-note.ts` sets
 * out why, and the reasoning is sound: somebody eleven days behind already
 * knows, and avoidance is the only real failure mode this app has. A picture
 * that turns up when you are behind is in obvious tension with that rule, so
 * it is worth being precise about why these are not a telling-off.
 *
 * The person in the clip is the one having a bad time, not the reader. It is
 * a joke made downward at the situation, in the register people already use
 * about their own timesheets, rather than a verdict delivered upward at a
 * person. The line beside it follows the same rule as every other line here:
 * it names the next action and says nothing about the backlog.
 *
 * And it is private. `My Week` is the only place these appear -- never the
 * team page, never the admin overview. Nobody's manager ever sees somebody
 * else's. That is the difference between a joke and a performance review.
 *
 * Exactly one is ever shown. The tiers are ordered in `behind.ts` precisely so
 * that somebody who is both a week behind and past a third of the month gets
 * the worse one alone, rather than a stack.
 *
 * Reduced motion gets the words, the still banner, and no flight at all.
 */

/*
 * Both the entrance and the resting slot are 3:2.
 *
 * That is not a coincidence and it is the only reason the flight looks like
 * one object moving. The clips themselves are different shapes -- the dog is
 * square, Abla Kamel is nearly 2:1 -- so both are cropped to the same ratio by
 * `object-cover` at both ends. Scaling 360x240 down to 96x64 is then a single
 * uniform transform with no reframing: the picture does not crop or stretch on
 * the way, it simply gets smaller and lands.
 */
const BIG_W = 360;
const BIG_H = 240;
const SMALL_W = 96;
const SMALL_H = 64;

/** Centre-stage before it flies, then the flight. */
const HOLD_MS = 1300;
const FLIGHT_MS = 700;

/*
 * `week-clear.mp4` is optional and may not be in `public/` at all.
 *
 * The celebration clip was not supplied with the other two, and shipping a
 * guessed one would have been worse than shipping none -- a meme that misses
 * is more conspicuous than no meme. So the banner does not depend on it: if
 * the file is absent the video element errors, hides itself, and the line
 * stands on its own. Drop any mp4 at that path and it appears, with no code
 * change and no deploy beyond the file.
 */
const CLIP: Record<Exclude<BehindTier, "none">, string> = {
  week: "/behind-week.mp4",
  month: "/behind-dog.mp4",
  clear: "/week-clear.mp4",
};

export function BehindMeme({ coverage }: { coverage: MonthCoverage | null }) {
  // Motion preference is a browser fact, so it is read after mount rather than
  // during render: the server has no opinion on it and guessing would make the
  // markup disagree with itself.
  const [stillOnly, setStillOnly] = useState(false);
  useEffect(() => {
    setStillOnly(window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }, []);

  const { tier, missing } = behindState(coverage);
  const slot = useRef<HTMLVideoElement | null>(null);
  // The inline clip is invisible until the flight lands on it, so the two are
  // never both on screen -- which would read as a duplicate rather than a move.
  const [landed, setLanded] = useState(false);
  // Set when the clip 404s, which is the supported state for the celebration
  // until its file exists.
  const [noClip, setNoClip] = useState(false);

  const src = tier === "none" ? null : CLIP[tier];

  useEffect(() => {
    if (!src || stillOnly || typeof document === "undefined") {
      setLanded(true);
      return;
    }
    const target = slot.current;
    if (!target) return;

    const rect = target.getBoundingClientRect();
    // Not laid out yet, or hidden. Nothing to fly towards, so do not pretend.
    if (rect.width === 0 || rect.height === 0) {
      setLanded(true);
      return;
    }

    setLanded(false);

    const fly = document.createElement("video");
    fly.src = src;
    fly.autoplay = true;
    fly.loop = true;
    fly.muted = true;
    fly.playsInline = true;
    fly.setAttribute("aria-hidden", "true");
    fly.style.cssText = [
      "position:fixed",
      "left:50%",
      "top:50%",
      `width:${BIG_W}px`,
      `height:${BIG_H}px`,
      `margin-left:${-BIG_W / 2}px`,
      `margin-top:${-BIG_H / 2}px`,
      "object-fit:cover",
      "border-radius:14px",
      "box-shadow:var(--shadow-raised)",
      "z-index:70",
      // It passes over the page: it must never eat a click meant for the grid.
      "pointer-events:none",
      "will-change:transform,opacity",
    ].join(";");
    // A missing file must not leave the resting clip invisible behind an
    // overlay that will never arrive.
    fly.addEventListener("error", () => {
      setNoClip(true);
      setLanded(true);
      fly.remove();
    });
    document.body.appendChild(fly);
    void fly.play().catch(() => undefined);

    // Where the slot's centre sits relative to the middle of the window, which
    // is where the flying copy starts.
    const dx = rect.left + rect.width / 2 - window.innerWidth / 2;
    const dy = rect.top + rect.height / 2 - window.innerHeight / 2;
    const scale = SMALL_W / BIG_W;

    const animation = fly.animate(
      [
        { transform: "translate3d(0,0,0) scale(1)", opacity: 1, offset: 0 },
        {
          transform: "translate3d(0,0,0) scale(1)",
          opacity: 1,
          offset: HOLD_MS / (HOLD_MS + FLIGHT_MS),
        },
        {
          transform: `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0) scale(${scale.toFixed(4)})`,
          opacity: 1,
          offset: 1,
        },
      ],
      {
        duration: HOLD_MS + FLIGHT_MS,
        // Slow out of the hold, quick across, settle at the end.
        easing: "cubic-bezier(0.6, 0, 0.2, 1)",
        fill: "forwards",
      },
    );

    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      setLanded(true);
      fly.remove();
    };
    animation.addEventListener("finish", finish);
    // A belt-and-braces timer: if the tab is backgrounded the animation may
    // never fire `finish`, and the inline clip must not stay invisible.
    const timer = window.setTimeout(finish, HOLD_MS + FLIGHT_MS + 400);

    return () => {
      window.clearTimeout(timer);
      animation.cancel();
      done = true;
      fly.remove();
      setLanded(true);
    };
  }, [src, stillOnly]);

  if (tier === "none" || !src) return null;

  const clear = tier === "clear";
  const headline = clear
    ? "Every day this week is in."
    : tier === "week"
      ? `Over a week of this month is still blank — ${missing} days.`
      : `${missing} day${missing === 1 ? "" : "s"} this month are still blank.`;
  const next = clear
    ? "Nothing owed. Today is the only one left to keep it that way."
    : tier === "week"
      ? "Start with the most recent one. The strip below goes straight there."
      : "Pick one off the strip below. They fill in faster than they look.";

  return (
    <section
      className={`flex items-center gap-4 rounded-xl border px-4 py-3 shadow-card ${
        clear ? "border-success/30 bg-success-soft" : "border-brand/30 bg-brand-soft"
      }`}
    >
      {!stillOnly && !noClip && (
        <video
          ref={slot}
          key={src}
          src={src}
          autoPlay
          loop
          muted
          playsInline
          aria-hidden="true"
          onError={() => setNoClip(true)}
          style={{ width: SMALL_W, height: SMALL_H }}
          className={`shrink-0 rounded-lg object-cover transition-opacity duration-200 ${
            landed ? "opacity-100" : "opacity-0"
          }`}
        />
      )}
      <div className="min-w-0">
        <p
          className={`text-[15px] leading-snug font-bold tracking-tight ${
            clear ? "text-success" : "text-brand"
          }`}
        >
          {headline}
        </p>
        <p className="mt-0.5 text-[13px] text-foreground/80">{next}</p>
      </div>
    </section>
  );
}
