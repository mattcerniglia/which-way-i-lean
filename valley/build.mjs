// Bundles the valley into one self-contained page. Run: npm install && npm run build
import { build } from "esbuild"; import { readFileSync, writeFileSync } from "node:fs";
const r = await build({ entryPoints: ["main.js"], bundle: true, minify: true, format: "iife", target: "es2022", write: false, legalComments: "none" });
writeFileSync("index.html", readFileSync("template.html", "utf8").replace("/*JS*/", () => r.outputFiles[0].text.replaceAll("</script", "<\\/script")));
