/**
 * Categorical colours for charts.
 *
 * Kijamii's design tokens carry one brand accent, which is the right answer for
 * buttons and the wrong one for a chart that has to tell seven accounts apart.
 * This is a separate, validated categorical set: eight hues in a fixed order,
 * with a second set of steps chosen for the dark surface rather than flipped
 * from the light one.
 *
 * The order is the accessibility mechanism, not decoration -- it is what keeps
 * adjacent slices distinguishable to colour-blind readers, so slots are
 * assigned in sequence and never shuffled or cycled.
 *
 * These hues were retuned for the magenta-purple-blue interface, but the hue
 * ORDER is the one that was validated and is deliberately unchanged: a set
 * built fresh in the brand family failed outright, because a brand magenta
 * next to a teal collapses to a delta-E of 3 under deuteranopia. Blue, violet
 * and magenta were already three of these eight slots; only the warm hues
 * moved, and the green became the lime ink so the chart nods to the accent
 * without a second brand colour entering the palette.
 *
 * Re-measured after the retune, on the new surfaces, with the data-viz
 * validator -- worst adjacent pair on the CVD measure against a target of 8:
 *
 *   light  10.9 (protan), tritan 12.4, normal-vision floor 22.6
 *   dark   10.1 (deutan), tritan  6.3, normal-vision floor 21.6
 *
 * Both are better than the set they replace, which measured 9.1 and 8.4.
 *
 * Three light-mode hues sit under 3:1 contrast on white, which is allowed only
 * where every value carries a visible label. The chart labels each account
 * directly, so identity never rests on colour alone. On the dark surface all
 * eight now clear 3:1 outright.
 */
export const CATEGORICAL = [
  { light: "#2E7BE0", dark: "#4A90E8" }, // blue
  { light: "#E8753C", dark: "#D9693A" }, // coral
  { light: "#14AE86", dark: "#15A07B" }, // aqua
  { light: "#E8A317", dark: "#D9A32E" }, // amber
  { light: "#E8599F", dark: "#DE6BA8" }, // magenta
  { light: "#6E9E12", dark: "#7FA62A" }, // lime ink
  { light: "#7B3FE4", dark: "#9B7BEE" }, // violet
  { light: "#E04A52", dark: "#E66B6B" }, // red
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
  unwritten: { light: "#7B3FE4", dark: "#9B7BEE" }, // violet — nothing written yet
  devoted: { light: "#2E7BE0", dark: "#4A90E8" }, // blue — depth
  juggler: { light: "#E8753C", dark: "#D9693A" }, // coral — motion
  "deep-worker": { light: "#14AE86", dark: "#15A07B" }, // aqua — long calm blocks
  sprinter: { light: "#E8A317", dark: "#D9A32E" }, // amber — speed
  metronome: { light: "#6E9E12", dark: "#7FA62A" }, // lime ink — steady growth
  polymath: { light: "#E8599F", dark: "#DE6BA8" }, // magenta — variety
  focused: { light: "#E04A52", dark: "#E66B6B" }, // red — single point
  steady: { light: "#2E7BE0", dark: "#4A90E8" },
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
  "#E8599F", // magenta
  "#B14BE0", // orchid
  "#7B3FE4", // violet
  "#5B6CF0", // indigo
  "#2E7BE0", // blue
  "#F07CB8", // pink
  "#D0FF6F", // Kijamii lime
  "#9B7BEE", // light violet
] as const;
