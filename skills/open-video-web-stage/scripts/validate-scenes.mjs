import fs from "node:fs";
import vm from "node:vm";

function validateHtml(file, html) {
  const errors = [];
  if (!/id=["']scene-content["']/i.test(html)) errors.push("missing #scene-content");
  if (!/#scene-content\s*\{[^}]*inset\s*:\s*80px\s+80px\s+160px[^}]*overflow\s*:\s*hidden/is.test(html)) {
    errors.push("#scene-content must use inset:80px 80px 160px and overflow:hidden");
  }
  if (!/window\.renderScene\s*=/i.test(html)) errors.push("missing window.renderScene");
  const body = html.match(/<body[^>]*>([\s\S]*?)<\/body>/i)?.[1] || "";
  const visibleBody = body.replace(/<script(?:\s[^>]*)?>[\s\S]*?<\/script>/gi, "").replace(/<!--[\s\S]*?-->/g, "").trim();
  if (!/^<main\s+id=["']scene-content["'][^>]*>[\s\S]*<\/main>$/i.test(visibleBody)) {
    errors.push("all visible body content must be inside #scene-content");
  }

  const scripts = [...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/gi)];
  if (!scripts.length) errors.push("missing inline script");
  scripts.forEach((match, index) => {
    try {
      new vm.Script(match[1], { filename: `${file}#script-${index + 1}` });
    } catch (error) {
      errors.push(error.message);
    }
  });
  return errors;
}

function selfTest() {
  const valid = `<style>#scene-content{position:absolute;inset:80px 80px 160px;overflow:hidden}</style><body><main id="scene-content"></main><script>window.renderScene=function(p){return p};</script></body>`;
  const invalid = `<body><main></main><script>window.renderScene=function(){)</script></body>`;
  if (validateHtml("valid.html", valid).length) throw new Error("valid scene rejected");
  if (validateHtml("invalid.html", invalid).length < 2) throw new Error("invalid scene accepted");
  process.stdout.write("scene validator self-test passed\n");
}

const args = process.argv.slice(2);
if (args[0] === "--self-test") {
  selfTest();
  process.exit(0);
}
if (!args.length) {
  process.stderr.write("usage: node validate-scenes.mjs <scene.html> [...]\n");
  process.exit(2);
}

const results = args.map((file) => {
  const html = fs.readFileSync(file, "utf8");
  const errors = validateHtml(file, html);
  return { file, ok: errors.length === 0, errors };
});
process.stdout.write(`${JSON.stringify({ ok: results.every((item) => item.ok), results }, null, 2)}\n`);
if (results.some((item) => !item.ok)) process.exitCode = 1;
