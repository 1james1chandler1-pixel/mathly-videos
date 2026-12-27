// Draws Mathly thumbnails (1080x1920 JPEG). Usage: node render.js hooks.txt cropsDir outDir
// hooks.txt lines: id|badge|Hook text with *accent words*
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [hooksFile, crops, out] = process.argv.slice(2);
const SETS = {
  quiz: [['#2b5cff', '#7a1fff', '#ffe14d'], ['#0077ff', '#00c2d6', '#fff04d'], ['#5a2bff', '#d026ff', '#5dffd2']],
  mistake: [['#ff2d3d', '#ff8a00', '#fff04d'], ['#e0115f', '#ff4d4d', '#ffe14d']],
  rapid: [['#ff7a00', '#ff2e88', '#fff04d'], ['#ff006e', '#8f2bff', '#ffe14d']],
  tf: [['#00a86b', '#007acc', '#fff04d'], ['#119a4a', '#5bbf00', '#fff04d']],
  seq: [['#9b1fff', '#ff3fa4', '#ffe14d']],
  odd: [['#008f9c', '#4b2bff', '#ffe14d']],
  handnote: [['#ff4f7b', '#ff9a3d', '#fff36b'], ['#12a5a0', '#2660ff', '#ffe14d'], ['#8a35ff', '#ff5b9a', '#ffe14d']],
  teaser: [['#d1007a', '#5a1fff', '#ffe14d'], ['#ff5a00', '#d4006a', '#fff04d'], ['#0058ff', '#8b1fff', '#5dffd2']],
  graph: [['#0a5cff', '#00b8a9', '#ffe14d'], ['#6a1bff', '#ff2e88', '#ffe14d']],
  other: [['#1f4bff', '#b01fff', '#ffe14d'], ['#e6006f', '#ff7b1f', '#fff04d'], ['#008a72', '#1b62ff', '#fff04d']],
};
const DECO = { quiz: '?', mistake: '✕', rapid: '5', tf: '?', seq: '…', odd: '!', teaser: '?', graph: 'ƒ' };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  fs.mkdirSync(out, { recursive: true });
  const seen = {};
  for (const line of fs.readFileSync(hooksFile, 'utf8').split('\n').filter(Boolean)) {
    const [id, badge, hook] = line.split('|'); const kind = id.split('-')[0], key = SETS[kind] ? kind : 'other';
    const n = (seen[key] = (seen[key] ?? -1) + 1), [c1, c2, acc] = SETS[key][n % SETS[key].length];
    const img = 'data:image/png;base64,' + fs.readFileSync(path.join(crops, id + '.png')).toString('base64');
    const text = hook.replace(/&/g, '&amp;').replace(/\*(.+?)\*/g, '<em>$1</em>');
    const tilt = n % 2 ? 2.2 : -2.2;
    await p.setContent(`<style>*{margin:0;box-sizing:border-box}body{width:1080px;height:1920px;overflow:hidden;font-family:Inter;background:linear-gradient(${n % 2 ? 150 : 210}deg,${c1},${c2});position:relative}
.rays{position:absolute;inset:-400px;background:repeating-conic-gradient(from 4deg at 50% 58%,rgba(255,255,255,.085) 0 9deg,transparent 9deg 18deg)}
.deco{position:absolute;font-weight:900;font-size:900px;line-height:1;color:rgba(255,255,255,.09);${n % 2 ? 'left:-60px' : 'right:-60px'};top:-120px;transform:rotate(${-tilt * 5}deg)}
.in{padding-bottom:80px;position:absolute;left:70px;right:70px;top:262px;height:1396px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:64px}
.badge{background:#0b0820;color:#fff;font-weight:800;font-size:44px;letter-spacing:1px;padding:16px 38px;border-radius:99px}
h1{font-weight:900;color:#fff;text-align:center;line-height:1.02;letter-spacing:-.035em;width:940px;text-wrap:balance;text-shadow:0 8px 0 rgba(10,5,40,.35),0 14px 40px rgba(10,5,40,.35)}h1 em{font-style:normal;color:${acc}}
.card{border:12px solid #fff;border-radius:48px;overflow:hidden;box-shadow:0 30px 70px rgba(5,0,40,.45);transform:rotate(${tilt}deg);line-height:0;background:#0b0820}
.logo{position:absolute;bottom:0;color:#fff;font-weight:900;font-size:50px;letter-spacing:-.03em}</style><div class=rays></div><div class=deco>${DECO[kind] || ''}</div>
<div class=in><div class=badge>${badge}</div><h1>${text}</h1><div class=card><img></div><div class=logo>mathly</div></div>`);
    await p.evaluate(async ([src, maxH]) => {
      await document.fonts.ready; const im = document.querySelector('img'); im.src = src; await im.decode();
      const h = document.querySelector('h1'); let s = 200; h.style.fontSize = s + 'px';
      while (s > 80 && (h.offsetHeight > maxH || h.scrollWidth > 940)) h.style.fontSize = (s -= 4) + 'px';
      const room = 1396 - 86 - 64 * 2 - h.offsetHeight - 24 - 110, k = Math.min(876 / im.naturalWidth, room / im.naturalHeight);
      im.style.width = im.naturalWidth * k + 'px'; im.style.height = im.naturalHeight * k + 'px';
    }, [img, ['quiz', 'tf', 'odd', 'graph'].includes(kind) ? 400 : 540]);
    await p.screenshot({ path: path.join(out, id + '.jpg'), type: 'jpeg', quality: 88 });
  }
  await b.close();
})();
