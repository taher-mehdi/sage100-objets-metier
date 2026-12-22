/**
 * Regenerates the social preview images (public/og/*.png, 1200x630) and the
 * apple-touch icon from SVG templates. Run with `npm run images` after changing
 * the branding; the PNGs are committed so the build does not depend on sharp.
 */
import fs from "node:fs";
import path from "node:path";
import sharp from "sharp";

const root = process.cwd();
const out = path.join(root, "public", "og");
fs.mkdirSync(out, { recursive: true });

const mark = (x, y, s) => `
  <g transform="translate(${x} ${y}) scale(${s / 32})">
    <rect x="1" y="1" width="30" height="30" rx="8" fill="#0b3d2a"/>
    <path d="M10 8H7.5v16H10" fill="none" stroke="#5fd39a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M22 8h2.5v16H22" fill="none" stroke="#5fd39a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="12" y="10" width="8" height="2.4" rx="1.2" fill="#ffffff"/>
    <rect x="12" y="14.8" width="8" height="2.4" rx="1.2" fill="#5fd39a"/>
    <rect x="12" y="19.6" width="5" height="2.4" rx="1.2" fill="#ffffff"/>
  </g>`;

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const FONT = "Segoe UI, Inter, Helvetica, Arial, sans-serif";

const variants = {
  default: { kicker: "Open-source Python SDK", lines: ["Sage 100 Business Objects,", "directly from Python."] },
  docs: { kicker: "Documentation", lines: ["Connect, read and integrate", "Sage 100 from Python."] },
  reference: { kicker: "API reference", lines: ["Every class, field and", "method of sage100."] },
  tutorials: { kicker: "Tutorials", lines: ["Build real Sage 100", "integrations step by step."] },
  community: { kicker: "Community", lines: ["Ask, share and contribute", "to PySage100."] },
};

for (const [name, v] of Object.entries(variants)) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#ffffff"/>
  <rect width="1200" height="12" fill="#007e45"/>
  <circle cx="1080" cy="560" r="260" fill="#e6f4ec"/>
  ${mark(80, 80, 72)}
  <text x="172" y="128" font-family="${FONT}" font-size="34" font-weight="700" fill="#0b3d2a">PySage100</text>
  <text x="80" y="250" font-family="${FONT}" font-size="30" font-weight="600" fill="#007e45">${esc(v.kicker)}</text>
  <text x="80" y="330" font-family="${FONT}" font-size="64" font-weight="700" fill="#191919">${esc(v.lines[0])}</text>
  <text x="80" y="410" font-family="${FONT}" font-size="64" font-weight="700" fill="#191919">${esc(v.lines[1])}</text>
  <text x="80" y="550" font-family="${FONT}" font-size="24" fill="#4d4d4d">Community project · not affiliated with or endorsed by Sage</text>
</svg>`;
  await sharp(Buffer.from(svg)).png().toFile(path.join(out, `${name}.png`));
}

const icon = `<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">
  <rect width="180" height="180" fill="#0b3d2a"/>${mark(18, 18, 144)}</svg>`;
await sharp(Buffer.from(icon)).png().toFile(path.join(root, "public", "apple-touch-icon.png"));

console.log(`generated ${Object.keys(variants).length} social images and apple-touch-icon.png`);
