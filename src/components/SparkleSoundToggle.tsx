import { useEffect, useState } from "react";
import { Volume2, VolumeX } from "lucide-react";

import { isSparkleMuted, setSparkleMuted } from "@/lib/sparkle-sound";
import { cn } from "@/lib/utils";

/**
 * Turn the new year chime off.
 *
 * It sits beside the theme toggle, because that is where people already look
 * for "make this app behave differently for me", and it is only rendered
 * while the sweep is in season -- a permanent speaker icon for a fortnight's
 * decoration would be a puzzle for the other fifty weeks.
 *
 * It starts unmuted on first paint and then reads the stored value in an
 * effect rather than during render. This page is server-rendered, where there
 * is no `localStorage` to read: deciding the icon during render would mean the
 * server says one thing, the browser says another, and React throws away the
 * markup over a speaker icon.
 *
 * Muting takes effect from the next sweep rather than silencing one already
 * playing. The chime is under a second long and scheduled in one go on the
 * audio clock, so by the time somebody has reacted to the noise and reached
 * for the button it has finished -- tearing down the audio graph mid-note to
 * honour a click that arrived late would cut it off with an audible pop,
 * which is a worse sound than the one being switched off.
 */
export function SparkleSoundToggle({ className }: { className?: string | undefined }) {
  const [muted, setMuted] = useState(false);

  useEffect(() => {
    setMuted(isSparkleMuted());
  }, []);

  const toggle = () => {
    const next = !muted;
    setMuted(next);
    setSparkleMuted(next);
  };

  return (
    <button
      type="button"
      onClick={toggle}
      aria-pressed={muted}
      title={muted ? "New year sound is off" : "New year sound is on"}
      className={cn(
        "grid size-8 place-items-center rounded-md border bg-surface-muted transition-colors",
        muted ? "text-muted-foreground hover:text-foreground" : "text-brand hover:text-brand/80",
        className,
      )}
    >
      {muted ? <VolumeX className="size-3.5" /> : <Volume2 className="size-3.5" />}
      <span className="sr-only">{muted ? "Turn the new year sound on" : "Turn it off"}</span>
    </button>
  );
}
