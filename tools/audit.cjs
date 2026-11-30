// Accessibility (axe WCAG 2 A/AA) and phone-overflow check against a local server.
// Usage: node tools/audit.cjs <path to axe.min.js> [base URL, default http://localhost:8099]
const { chromium } = require("playwright");
const fs = require("fs");
const axe = fs.readFileSync(process.argv[2], "utf8");
const base = process.argv[3] || "http://localhost:8099";
const pages = ["/", "/about-us/", "/contact-us/", "/insurance/", "/areas-we-serve/", "/patients/", "/help-faqs/",
  "/careers/", "/our-services/", "/premera-psychiatrist-washington/", "/notice-of-privacy-practices/", "/blog/"];
(async () => {
  const b = await chromium.launch();
  for (const w of [1280, 375]) {
    const p = await b.newPage({ viewport: { width: w, height: 900 } });
    const errs = [];
    p.on("pageerror", (e) => errs.push(e.message));
    for (const u of pages) {
      await p.goto(base + u, { waitUntil: "networkidle" });
      const ov = await p.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      let v = [];
      if (w === 1280) {
        await p.addScriptTag({ content: axe });
        v = await p.evaluate(async () => (await axe.run(document, { runOnly: ["wcag2a", "wcag2aa"] })).violations.map((x) => `${x.id}(${x.nodes.length})`));
      }
      console.log(w, u, ov ? "OVERFLOW" : "ok", v.join(" "));
    }
    if (errs.length) console.log("JS errors", errs);
  }
  await b.close();
})();
