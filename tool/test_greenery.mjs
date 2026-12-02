import { VmfDoc } from "./lib/vmf.mjs";
import { addStreetGreenery } from "./lib/street_greenery.mjs";

const doc = new VmfDoc();
const stats = {};
addStreetGreenery(doc, {
  roads: [[[0, 0], [3000, 0]]],
  H: () => 0,
  r2: (n) => Math.round(n),
  stats,
  inBuilding: () => false,
  onRoad: () => false,
  inRegion: () => true,
  rng: () => 0.2,
});
console.log("entities", doc.entities.length, "solids", doc.solids.length, stats);
console.log(doc.entities.slice(0, 2).join("\n").slice(0, 800));

