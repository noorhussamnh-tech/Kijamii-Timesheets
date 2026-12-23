import { useEffect, useState } from "react";

import { behindState } from "@/lib/domain/behind";
import type { MonthCoverage } from "@/lib/domain/coverage";

/**
 * The dog, for a month that has got away from somebody.
 *
 * This page has a standing rule that it never scolds -- `daily-note.ts` sets
 * out why, and the reasoning is sound: somebody eleven days behind already
 * knows, and avoidance is the only real failure mode this app has. A picture
 * that turns up when you are behind is in obvious tension with that rule, so
 * it is worth being precise about why this one is not a telling-off.
 *
 * The dog is the one having a bad time, not the reader. It is a joke made
 * downward at the situation, in the register people already use about their
 * own timesheets, rather than a verdict delivered upward at a person. The copy
 * beside it follows the same rule as every other line here: it names the next
 * action and says nothing about the backlog.
 *
 * And it is private. `My Week` is the only place it appears -- never the team
 * page, never the admin overview. Nobody's manager ever sees somebody else's
 * dog. That is the difference between a joke and a performance review, and it
 * is the reason this is safe to do at all.
 *
 * Reduced motion gets the words without the loop. A looping clip is a small
 * thing to sit beside, and somebody who has asked for less movement did not
 * make an exception for dogs.
 */
export function BehindMeme({ coverage }: { coverage: MonthCoverage | null }) {
  // Motion preference is a browser fact, so it is read after mount rather than
  // during render: the server has no opinion on it and guessing would make the
  // markup disagree with itself.
  const [stillOnly, setStillOnly] = useState(false);
  useEffect(() => {
    setStillOnly(window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }, []);

  const { wellBehind, missing } = behindState(coverage);
  if (!wellBehind) return null;

  return (
    <section className="flex items-center gap-4 rounded-xl border border-brand/30 bg-brand-soft px-4 py-3 shadow-card">
      {!stillOnly && (
        <video
          src="/behind-dog.mp4"
          autoPlay
          loop
          muted
          playsInline
          aria-hidden="true"
          className="size-16 shrink-0 rounded-lg object-cover"
        />
      )}
      <div className="min-w-0">
        <p className="text-[15px] leading-snug font-bold tracking-tight text-brand">
          {missing} day{missing === 1 ? "" : "s"} this month are still blank.
        </p>
        <p className="mt-0.5 text-[13px] text-foreground/80">
          Pick one off the strip below. They fill in faster than they look.
        </p>
      </div>
    </section>
  );
}
