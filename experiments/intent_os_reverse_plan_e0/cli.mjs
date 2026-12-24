// Local read-only CLI. Consumes the validated snapshot on stdin.
import { readFileSync } from "node:fs";
import { plan, renderPlan } from "./planner.mjs";
const args = process.argv.slice(2);
if (args.length < 1 || args.length > 2 || (args.length === 2 && args[1] !== "--html")) {
  console.error("Usage: node cli.mjs GOAL_ID [--html] < validated-snapshot.json");
  process.exitCode = 2;
} else {
  try {
    const snapshot = JSON.parse(readFileSync(0, "utf8"));
    // No trusted allocator transport has been qualified. Do not accept caller
    // observations in this CLI; the pure planner supports them as unverified.
    const result = plan(snapshot, args[0]);
    console.log(args[1] === "--html" ? renderPlan(result) : JSON.stringify(result, null, 2));
    if (result.status === "UNKNOWN") process.exitCode = 1;
  } catch (err) {
    console.error(String(err.message));
    process.exitCode = 2;
  }
}
