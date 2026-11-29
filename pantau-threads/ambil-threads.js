// Pakai: node ambil-threads.js > hasil.json
// Membaca halaman tag Threads publik (tanpa login) dengan Chromium lokal, gratis.
const { chromium } = require('playwright');
// Kata kunci prospek: postingan yang memuat salah satu kata ini ditandai prospek=true.
const KATA_PROSPEK = /(vendor|wedding organi[sz]er|wedding planner|\bWO\b|\bWP\b|cari|nyari|rekomendasi|rekomen|recommend|spill|nanya|tanya|butuh|looking for|help|suggest|drop your|ada yang tau|info dong)/i;
const TAGS = ['weddingjakarta','weddingtangerang','weddingbandung','weddingthreads',
  'Wedding Threads','Vendor Wedding','vendorwedding','weddingorganizer','persiapannikah','bridetobe'];
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ locale: 'id-ID',
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36' });
  const out = {};
  for (const tag of TAGS) {
    const p = await ctx.newPage();
    try {
      await p.goto('https://www.threads.com/search/?q=' + encodeURIComponent(tag) + '&serp_type=tags',
        { waitUntil: 'domcontentloaded', timeout: 60000 });
      await p.waitForTimeout(5000);
      out[tag] = await p.evaluate(() => {
        const uniq = el => new Set([...el.querySelectorAll('a[href*="/post/"]')]
          .map(a => a.href.split('/post/')[1].split(/[/?]/)[0])).size;
        const seen = new Set(), posts = [];
        for (const a of document.querySelectorAll('a[href*="/post/"]')) {
          const url = a.href.replace(/\/media.*$/, '').split('?')[0];
          if (seen.has(url)) continue; seen.add(url);
          let el = a;
          while (el.parentElement && uniq(el.parentElement) === 1) el = el.parentElement;
          const time = el.querySelector('time');
          posts.push({ url, waktu: time ? time.getAttribute('datetime') : null,
            teks: el.innerText.replace(/\n{2,}/g, '\n').slice(0, 1500) });
        }
        return posts;
      });
      for (const x of out[tag]) {
        const m = x.teks.match(KATA_PROSPEK);
        x.prospek = !!m; x.kata_kunci = m ? m[1].toLowerCase() : null;
        x.sebut_vendor = /vendor/i.test(x.teks);
        x.sebut_wo = /(\bWO\b|wedding organi[sz]er|wedding planner)/i.test(x.teks);
      }
    } catch (e) { out[tag] = { error: String(e) }; }
    await p.close();
  }
  await b.close();
  console.log(JSON.stringify(out, null, 1));
})();
