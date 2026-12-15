// Colour and icon per result. One place, so every screen agrees.
export const CLASS_STYLE: Record<string, { color: string; bg: string; ring: string; text: string }> = {
  healthy: { color: "#15803d", bg: "bg-emerald-50", ring: "ring-emerald-200", text: "text-emerald-900" },
  yellow_rust: { color: "#d97706", bg: "bg-amber-50", ring: "ring-amber-200", text: "text-amber-900" },
  septoria: { color: "#9a3412", bg: "bg-orange-50", ring: "ring-orange-200", text: "text-orange-950" },
  other_wheat_condition: { color: "#2f6fb3", bg: "bg-slate-50", ring: "ring-slate-200", text: "text-slate-900" },
  unsure: { color: "#64748b", bg: "bg-stone-100", ring: "ring-stone-300", text: "text-stone-900" },
};
export const styleFor = (label: string | null | undefined) => CLASS_STYLE[label ?? "unsure"] ?? CLASS_STYLE.unsure;

export const YR19_SCALE = [
  { code: "Immune", name: "No infection", desc: "No visible rust.", color: "#2e7d32" },
  { code: "R", name: "Resistant", desc: "Small dead or pale flecks; few or no pustules.", color: "#689f38" },
  { code: "MR", name: "Moderately resistant", desc: "Small pustules ringed by dead tissue.", color: "#afb42b" },
  { code: "MR-MS", name: "Intermediate", desc: "A mix of MR and MS reactions on the leaf.", color: "#f9a825" },
  { code: "MS", name: "Moderately susceptible", desc: "Medium pustules with yellowing; little dead tissue.", color: "#ef6c00" },
  { code: "S", name: "Susceptible", desc: "Large, abundant pustules; no dead tissue around them.", color: "#c62828" },
];
