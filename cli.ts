import { spawnSync } from "node:child_process";
import { createTechAI, VERSION } from "./mod.ts";

const args = process.argv.slice(2);

if (args.includes("publish")) {
  const res = spawnSync("npx", ["jsr", "publish", ...args.filter((a) => a !== "publish")], {
    stdio: "inherit",
    shell: true,
  });
  process.exit(res.status ?? 0);
}

if (args.includes("-v") || args.includes("--version")) {
  console.log(`techai v${VERSION}`);
  process.exit(0);
}

const i = args.findIndex((a) => a === "-n" || a === "--name");
const name = i !== -1 ? args[i + 1] : undefined;

console.log(createTechAI({ name }).greet());