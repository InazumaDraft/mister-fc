import sharp from 'sharp'
import fs from 'node:fs'
const M = (s = 1, cx = 256, cy = 268) => {
  // la «M» del favicon (32×32 → 512×512), escalada alrededor del centro
  const p = [[136, 368], [136, 168], [256, 288], [376, 168], [376, 368]].map(([x, y]) => [cx + (x - 256) * s, cy + (y - 268) * s])
  return `<path d="M${p.map((q) => q.join(' ')).join(' L')}" fill="none" stroke="#0b1310" stroke-width="${51 * s}" stroke-linecap="round" stroke-linejoin="round"/>`
}
const any = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="120" fill="#c8f23a"/>${M(1)}</svg>`
const full = (s) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" fill="#c8f23a"/>${M(s)}</svg>`
const out = '/home/user/mister-fc/web/icons'
await sharp(Buffer.from(any)).resize(192, 192).png().toFile(`${out}/icon-192.png`)
await sharp(Buffer.from(any)).resize(512, 512).png().toFile(`${out}/icon-512.png`)
await sharp(Buffer.from(full(0.72))).resize(512, 512).png().toFile(`${out}/maskable-512.png`)
await sharp(Buffer.from(full(0.86))).resize(180, 180).png().toFile(`${out}/apple-touch-icon.png`)
// imagen para las vistas previas del enlace (WhatsApp, Telegram…): 1200×630
const og = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630">
  <defs><radialGradient id="g" cx="0.85" cy="0" r="0.9"><stop offset="0" stop-color="#c8f23a" stop-opacity="0.28"/><stop offset="1" stop-color="#0b1310" stop-opacity="0"/></radialGradient></defs>
  <rect width="1200" height="630" fill="#0b1310"/><rect width="1200" height="630" fill="url(#g)"/>
  <g fill="none" stroke="#e6efe9" stroke-opacity="0.06" stroke-width="3"><circle cx="980" cy="315" r="120"/><path d="M980 0v630M600 0v630"/></g>
  <g transform="translate(96 150) scale(0.62)"><rect width="512" height="512" rx="120" fill="#c8f23a"/>${M(1)}</g>
  <text x="460" y="285" font-family="DejaVu Sans, Arial, sans-serif" font-size="96" font-weight="700" fill="#e6efe9">Míster FC</text>
  <text x="462" y="352" font-family="DejaVu Sans, Arial, sans-serif" font-size="34" fill="#93a69b">Mánager de fútbol · 193 ligas reales</text>
  <text x="462" y="402" font-family="DejaVu Sans, Arial, sans-serif" font-size="34" fill="#93a69b">Juega gratis en el navegador</text>
</svg>`
await sharp(Buffer.from(og)).png().toFile('/home/user/mister-fc/web/og-image.png')
for (const f of fs.readdirSync(out)) console.log(f, fs.statSync(`${out}/${f}`).size)
console.log('og', fs.statSync('/home/user/mister-fc/web/og-image.png').size)
