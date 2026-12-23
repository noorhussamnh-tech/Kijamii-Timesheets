/**
 * Categorical colours for charts.
 *
 * Purple, magenta, lime, black and grey. Nothing else -- no blue, no warm
 * hues. Eight slots in a fixed order, with a second set built for the dark
 * surface rather than flipped from the light one.
 *
 * With only five families to draw on, hue can no longer do the separating, so
 * LIGHTNESS does: the two purples sit at opposite ends of the range, and so do
 * the two magentas and the two limes. That turns out to be the better
 * mechanism rather than a worse one, because colour-blindness flattens hue and
 * leaves lightness alone.
 *
 * Measured on ALL pairs, not just neighbours -- which is the honest test here,
 * since a stacked bar puts every account on screen at once:
 *
 *                       worst all-pairs CVD    normal vision
 *   this palette, light        11.7                16.0
 *   this palette, dark          9.3                16.7
 *   the rainbow it replaces      3.2                 7.1   <- fails both
 *
 * The set this replaced passed on adjacent pairs and failed badly on all of
 * them: its orange and its green were 3.2 apart under protanopia, and its red
 * and orange 7.1 apart for a reader with full colour vision. Two accounts in
 * one chart were effectively the same colour. This palette clears the targets
 * (8 for CVD, 15 for normal vision) on every pair.
 *
 * Two checks are knowingly not met, and both are inherent to the brief rather
 * than fixable within it:
 *
 *   - Chroma floor. Grey and black have almost no chroma; that is what makes
 *     them grey and black. The validator flags any slot under 0.10.
 *   - Lightness band. The lime is lighter than the band's 0.78 ceiling and the
 *     black is darker than its 0.43 floor. Pulling the lime into the band
 *     turns it into grass green -- Kijamii lime only reads as lime up near
 *     L 0.86 -- and pulling the black up stops it being black.
 *
 * Both are allowed where every value carries a visible label, and the chart
 * labels each account directly, so identity never rests on colour alone.
 *
 * The order is still assigned in sequence and never shuffled or cycled.
 */
export const CATEGORICAL = [
  { light: "#8900D4", dark: "#8F3AD1" }, // purple, deep
  { light: "#BBED26", dark: "#ADE74E" }, // lime, bright
  { light: "#2A2538", dark: "#8D8A97" }, // black on light; mid grey on dark, where black is invisible
  { light: "#F591CD", dark: "#FF8CCD" }, // magenta, pale
  { light: "#87848F", dark: "#D9D5E1" }, // grey
  { light: "#A9177E", dark: "#C5006D" }, // magenta, deep
  { light: "#759B21", dark: "#6FA439" }, // lime, deep
  { light: "#AB79F5", dark: "#A684FF" }, // purple, light
] as const;

/**
 * How many accounts get their own colour before the rest fold into "Other".
 *
 * Past this the palette would have to invent hues, and a chart with a dozen
 * near-identical slices answers no question anybody asked.
 */
export const MAX_SERIES = 7;

/** The slot for a series, by its position. Never cycles past the palette. */
export function seriesColor(index: number, dark: boolean): string {
  const slot = CATEGORICAL[Math.min(index, CATEGORICAL.length - 1)]!;
  return dark ? slot.dark : slot.light;
}

/**
 * A hue per work personality, so the card is recognisably *yours* rather than
 * the same slab of brand colour for everyone.
 *
 * Fixed per personality, never assigned by rank or in the order results
 * arrive: the point is that "The Devoted" looks the same every time you see
 * it, the way a team colour does.
 */
export const PERSONALITY_COLORS: Record<string, { light: string; dark: string }> = {
  unwritten: { light: "#87848F", dark: "#D9D5E1" }, // grey — nothing written yet
  devoted: { light: "#8900D4", dark: "#8F3AD1" }, // deep purple — depth
  juggler: { light: "#F591CD", dark: "#FF8CCD" }, // pale magenta — motion
  "deep-worker": { light: "#2A2538", dark: "#8D8A97" }, // black — long calm blocks
  sprinter: { light: "#BBED26", dark: "#ADE74E" }, // bright lime — speed
  metronome: { light: "#759B21", dark: "#6FA439" }, // deep lime — steady growth
  polymath: { light: "#AB79F5", dark: "#A684FF" }, // light purple — variety
  focused: { light: "#A9177E", dark: "#C5006D" }, // deep magenta — single point
  steady: { light: "#8900D4", dark: "#8F3AD1" },
};

export function personalityColor(id: string, dark: boolean): string {
  const slot = PERSONALITY_COLORS[id] ?? PERSONALITY_COLORS["steady"]!;
  return dark ? slot.dark : slot.light;
}

/**
 * Confetti.
 *
 * The one palette in the app with no accessibility job to do: the burst is
 * `aria-hidden`, nothing is identified by its colour, and no number depends on
 * telling two pieces apart. So it is the house gradient and nothing else --
 * magenta through violet to blue, with the Kijamii lime as the single bright
 * note, which is exactly where a brand colour that cannot carry text belongs.
 *
 * The glitter is not in here. Confetti.tsx mixes its own metals -- gold,
 * silver, cold white -- through every burst, and tinting those in the brand
 * palette would turn the sparkle into more paper, smaller.
 */
export const CELEBRATION = [
  "#C5006D", // magenta, deep
  "#FF47AF", // magenta, hot
  "#F591CD", // magenta, pale
  "#8900D4", // purple, vivid
  "#A684FF", // purple, light
  "#D0FF6F", // Kijamii lime
  "#BBED26", // lime, bright
  "#E8E4F0", // near-white, the one neutral
] as const;
