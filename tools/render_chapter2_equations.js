"use strict";

const fs = require("fs");
const path = require("path");
const sharp = require("sharp");
const { mathjax } = require("mathjax-full/js/mathjax.js");
const { TeX } = require("mathjax-full/js/input/tex.js");
const { SVG } = require("mathjax-full/js/output/svg.js");
const { liteAdaptor } = require("mathjax-full/js/adaptors/liteAdaptor.js");
const { RegisterHTMLHandler } = require("mathjax-full/js/handlers/html.js");
const { AllPackages } = require("mathjax-full/js/input/tex/AllPackages.js");

const outputDir = process.argv[2];
if (!outputDir) {
  throw new Error("Missing output directory");
}
fs.mkdirSync(outputDir, { recursive: true });

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const tex = new TeX({ packages: AllPackages });
const svgOutput = new SVG({ fontCache: "local" });
const document = mathjax.document("", { InputJax: tex, OutputJax: svgOutput });

function toSvg(latex) {
  const html = adaptor.outerHTML(document.convert(latex, { display: true }));
  const start = html.indexOf("<svg");
  const end = html.indexOf("</svg>");
  let svg = html.slice(start, end + 6);
  if (!/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/.test(svg)) {
    svg = svg.replace(/<svg /, '<svg xmlns="http://www.w3.org/2000/svg" ');
  }
  svg = svg.replace(/currentColor/g, "#000000");
  return Buffer.from(svg);
}

async function render(name, latex) {
  await sharp(toSvg(latex), { density: 360 })
    .png()
    .toFile(path.join(outputDir, name));
}

Promise.all([
  render("equation_2_1.png", String.raw`c_i=\min\left(1,w_i\times g_i\right)`),
  render("equation_2_2.png", String.raw`S=100\times\min\left\{1,m\left[1-\prod_{i\in M}\left(1-c_i\right)\right]\right\}`),
]).catch((error) => {
  process.stderr.write(String(error));
  process.exit(1);
});
