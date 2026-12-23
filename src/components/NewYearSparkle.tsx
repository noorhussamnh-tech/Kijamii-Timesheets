import { useEffect, useRef } from "react";

import { isSparkleMuted } from "@/lib/sparkle-sound";

/**
 * A sweep of glitter across the page, left to right, for the new year.
 *
 * It fires once when the timesheet opens and is gone inside four seconds. That
 * budget is the whole design: this runs on the page people are made to visit,
 * on a task they already resent before anybody added sparkles to it. Anything
 * that blocks a click, or that has to be waited out before a row can be typed,
 * turns a small piece of delight into a toll.
 *
 * So, like `Confetti`, it animates `transform` and `opacity` only -- both go to
 * the compositor, off the main thread -- and the layer carries
 * `pointer-events: none`, so the page underneath stays live the whole time. You
 * can start typing into Monday while it is still crossing the screen.
 *
 * The sweep is not a field that fades in. Each speck's start is a function of
 * where it sits horizontally, so the left edge lights first and the leading
 * edge travels right. Spread them randomly in time instead and the effect
 * collapses into a shimmer that happens everywhere at once, which is a very
 * ordinary thing to look at.
 *
 * Density is biased to the left and the band descends gently as it crosses,
 * because an even dusting reads as noise on the lens rather than as something
 * thrown. Most specks are round and a few are four-point stars, and that ratio
 * is deliberate: all stars looks like clip art, no stars looks like dust.
 *
 * Metals only -- silver, gold, a cold white. The brand palette is three feet
 * away on the rail and in the confetti, and tinting glitter magenta would make
 * it read as more confetti, smaller, rather than as light catching something.
 *
 * It is appended to document.body rather than rendered in place. `position:
 * fixed` resolves against the nearest ancestor carrying a transform, filter or
 * backdrop-filter, and this app has a `backdrop-blur` header -- rendered inside
 * the page, the sweep could be quietly trapped inside it.
 *
 * It does nothing at all when the viewer has asked for reduced motion. For
 * somebody with vestibular sensitivity a screenful of drifting specks is not a
 * small delight, and "it is only for the new year" is not a reason to make them
 * sit through it.
 */

/*
 * Half of this app is a white page.
 *
 * The reference for this was white glitter on black, and white glitter on
 * black is lovely -- it is also completely invisible on the right-hand side of
 * every screen here, which is a white card on a near-white canvas. A sweep
 * that exists on the rail and stops dead at the content area is worse than no
 * sweep.
 *
 * So the metals are kept for the character they give on the dark rail, and
 * they are outnumbered by mid-tone brand colours, which are the only things
 * that read on both. Gold carries the new year; the magenta, violet and lime
 * are already the house palette, so the sweep looks like this product
 * celebrating rather than a stock glitter overlay dropped on top of it.
 */
const SPARKS = [
  "#E8A317", // gold
  "#C5006D", // deep magenta
  "#ffffff", // white, for the dark rail
  "#8900D4", // purple
  "#7FA62A", // lime ink
  "#ffd978", // pale gold
  "#E8599F", // magenta
  "#6D28C8", // deep violet
] as const;

/** A four-point sparkle. */
const STAR = "polygon(50% 0%, 61% 39%, 100% 50%, 61% 61%, 50% 100%, 39% 61%, 0% 50%, 39% 39%)";

/** How long the leading edge takes to cross the screen. */
const SWEEP_MS = 2400;

const rand = (min: number, max: number) => min + Math.random() * (max - min);

/*
 * The chime.
 *
 * Synthesised rather than shipped. A sparkle is a handful of very short, very
 * high bell tones with a fast decay, which is about twenty lines of Web Audio
 * and no asset at all -- no file in the repo, no request on load, nothing to
 * licence, and the timing can be tuned against the sweep instead of against
 * whatever a stock clip happened to be cut to.
 *
 * Notes are drawn from a pentatonic set, so they cannot land on a dissonant
 * interval no matter which order the random draw puts them in. They are
 * staggered across the first second so the sound twinkles alongside the
 * glitter rather than arriving as one hit at the start.
 *
 * Deliberately quiet. This plays in an open-plan office, on a page somebody
 * may have opened in a meeting, and a cheerful noise at full volume on a
 * timesheet is a way to make people dread opening it.
 *
 * Browsers block audio until the page has been interacted with, so on a cold
 * load -- typing the URL, or a refresh -- this is silently refused by the
 * browser and only the glitter plays. Arriving by clicking a link inside the
 * app usually counts as the gesture and it sounds. That is the browser's call
 * and not something the app can or should force, so a refusal is swallowed
 * rather than retried.
 */
const NOTES = [1568, 1760, 2093, 2349, 2637, 3136, 3520, 4186] as const;

function playChime(): (() => void) | undefined {
  if (isSparkleMuted()) return undefined;

  const Ctor =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctor) return undefined;

  let ctx: AudioContext;
  try {
    ctx = new Ctor();
  } catch {
    return undefined;
  }
  // Suspended means the browser is waiting for a gesture. Ask once; if the ask
  // is refused there is nothing further to do and nothing to report.
  void ctx.resume?.().catch(() => undefined);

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

  // Closing frees the hardware; without it a tab that is opened repeatedly
  // accumulates audio contexts until the browser refuses to make more.
  const timer = window.setTimeout(() => void ctx.close().catch(() => undefined), 2400);
  return () => {
    window.clearTimeout(timer);
    void ctx.close().catch(() => undefined);
  };
}

/*
 * Specks, from the viewport's area.
 *
 * The first attempt at this used a tenth of the count and read as dust on the
 * lens rather than as glitter thrown across the screen. Each speck only lives
 * a second or two inside a sweep of similar length, so only a fraction is ever
 * lit at once -- the number on screen at any instant is far smaller than the
 * number created, and the count has to be set for the instant, not the total.
 *
 * About 1,200 on a laptop. That is a lot of elements, and it is affordable for
 * the same reason `Confetti` can throw 1,800: nothing here animates a property
 * that triggers layout or paint, so the cost is a one-off to create them and
 * then the compositor's problem rather than the main thread's. The ceiling
 * exists anyway, because a 5K monitor would otherwise scale this past the
 * point where creating the elements is itself a stutter.
 */
function speckCount(width: number, height: number): number {
  const area = Math.max(width, 320) * Math.max(height, 480);
  return Math.round(Math.min(1500, Math.max(600, area / 850)));
}

export function NewYearSparkle({ fire }: { fire: boolean }) {
  const host = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!fire || typeof document === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    // Reduced motion covers this too. Somebody who has asked for less
    // stimulus has not asked to be surprised by a noise instead.
    const stopSound = playChime();

    const layer = document.createElement("div");
    layer.setAttribute("aria-hidden", "true");
    layer.style.cssText = "position:fixed;inset:0;z-index:60;pointer-events:none;overflow:hidden";
    document.body.appendChild(layer);
    host.current = layer;

    const animations: Animation[] = [];
    const fragment = document.createDocumentFragment();
    const total = speckCount(window.innerWidth, window.innerHeight);
    let lastEnd = 0;

    for (let i = 0; i < total; i += 1) {
      const speck = document.createElement("span");

      // Biased left, which is what gives the trail a dense head and a
      // thinning tail. Squaring the draw crowded it so hard toward zero that
      // the head was beautiful and the second half of the crossing was empty;
      // 1.5 keeps the head and carries the tail across the rest of the screen.
      const t = Math.random() ** 1.5;
      const x = -4 + t * 108;
      // The band drifts downward as it crosses, with each speck scattered
      // around that line rather than sitting on it.
      const band = 12 + (x / 108) * 42;
      const y = band + (Math.random() + Math.random() - 1) * 34;

      const star = i % 8 === 0;
      const size = star ? rand(5, 10) : rand(1.5, 4);
      const color = SPARKS[i % SPARKS.length] ?? "#ffffff";

      speck.style.cssText = [
        "position:absolute",
        `left:${x.toFixed(2)}%`,
        `top:${y.toFixed(2)}%`,
        `width:${size.toFixed(1)}px`,
        `height:${size.toFixed(1)}px`,
        `background:${color}`,
        star ? `clip-path:${STAR}` : "border-radius:50%",
        // The glow is what makes a two-pixel speck visible at all. Without it
        // the glitter is on the page and nobody sees it.
        // Tight, and with no spread. A wide soft glow was the first attempt
        // and it was the whole problem: over the white card it stopped being
        // glitter and became coloured smudges, which read as a dirty lens or
        // a rendering fault rather than as light. Glitter is a hard bright
        // point with a halo you can barely see -- the halo is for the dark
        // rail, where a three-pixel dot would otherwise vanish.
        `box-shadow:0 0 ${(size * 1.3).toFixed(1)}px ${color}`,
        "opacity:0",
        "will-change:transform,opacity",
      ]
        .filter(Boolean)
        .join(";");
      fragment.appendChild(speck);

      // Position decides when: this is what makes it a sweep rather than a
      // shimmer. The jitter stops the leading edge being a ruled line.
      const delay = (x / 108) * SWEEP_MS + rand(0, 340);
      // Longer than the first pass. Density on screen is a product of how
      // many exist and how long each stays lit, and stretching the life
      // overlaps the waves rather than simply adding more specks to count.
      const duration = rand(1200, 2300);
      lastEnd = Math.max(lastEnd, delay + duration);

      const drift = rand(14, 70);
      const spin = star ? rand(-140, 140) : 0;

      animations.push(
        speck.animate(
          [
            { transform: "translate3d(0,0,0) scale(0.2) rotate(0deg)", opacity: 0 },
            {
              transform: `translate3d(${(drift * 0.4).toFixed(0)}px, ${rand(-6, 10).toFixed(0)}px, 0) scale(1) rotate(${(spin * 0.4).toFixed(0)}deg)`,
              // Never fully opaque. This passes over live content, and a
              // speck at full strength on top of a word is a defect.
              opacity: 0.9,
              offset: 0.35,
            },
            {
              transform: `translate3d(${drift.toFixed(0)}px, ${rand(4, 22).toFixed(0)}px, 0) scale(0.25) rotate(${spin.toFixed(0)}deg)`,
              opacity: 0,
            },
          ],
          { duration, delay, easing: "cubic-bezier(0.3, 0.7, 0.4, 1)", fill: "forwards" },
        ),
      );
    }

    layer.appendChild(fragment);

    // The layer goes when the last speck has burned out, or on unmount --
    // whichever is first, so navigating away mid-sweep leaves nothing behind.
    let done = false;
    const remove = () => {
      if (done) return;
      done = true;
      for (const animation of animations) animation.cancel();
      layer.remove();
      host.current = null;
    };
    const timer = window.setTimeout(remove, lastEnd + 300);

    return () => {
      window.clearTimeout(timer);
      stopSound?.();
      remove();
    };
  }, [fire]);

  return null;
}

/**
 * Whether the sweep is in season.
 *
 * A seasonal flourish with no end date is not seasonal, it is permanent, and
 * the person who has to notice that in March and ask for it to come out is the
 * one who asked for it in December. It switches itself off instead.
 *
 * Inclusive of both ends, read in the viewer's own local time, which for this
 * agency means Cairo without having to hard-code a zone. To change the window,
 * or to retire it, this is the only thing to edit.
 */
export function isNewYearSeason(now: Date = new Date()): boolean {
  const month = now.getMonth(); // 0-indexed: 11 is December, 0 is January
  const day = now.getDate();
  if (month === 11 && day >= 23) return true;
  if (month === 0 && day <= 6) return true;
  return false;
}
