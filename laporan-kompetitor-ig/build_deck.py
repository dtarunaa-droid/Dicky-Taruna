# -*- coding: utf-8 -*-
"""Laporan kegiatan IG WO kompetitor vs Ohana. Input: posts.json (Supermetrics IGPD2 BusinessDiscoveryMedia)."""
import json, statistics as st, sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUT = sys.argv[1] if len(sys.argv) > 1 else "laporan.pptx"
rows = json.load(open("posts.json"))

PLUM = RGBColor(0x5B, 0x2A, 0x4E); GOLD = RGBColor(0xB8, 0x8A, 0x2E); CREAM = RGBColor(0xFB, 0xF7, 0xF2)
INK = RGBColor(0x2B, 0x25, 0x2A); MUTED = RGBColor(0x7A, 0x6F, 0x76); WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ROSE = RGBColor(0xF3, 0xE6, 0xEA); LINE = RGBColor(0xE4, 0xD9, 0xDE)
HF, BF = "Georgia", "Calibri"

ACC = ["ohana_enterprise", "alisshabride", "premiere_wo", "jevahre.enterprise", "karabrides", "luvewedding"]
LABEL = {"ohana_enterprise": "Ohana", "alisshabride": "Alissha Bride", "premiere_wo": "Premiere WO",
         "jevahre.enterprise": "Jevahre", "karabrides": "Kara Brides", "luvewedding": "Luve Wedding"}
FOL = {"alisshabride": 485298, "ohana_enterprise": 370812, "karabrides": 43931, "luvewedding": 22271,
       "jevahre.enterprise": 16239, "premiere_wo": 14155}

S = {}
for u in ACC:
    rs = [r for r in rows if r["user"] == u]
    L = [r["likes"] or 0 for r in rs]; C = [r["com"] or 0 for r in rs]
    V = [r["views"] for r in rs if r["views"]]
    types = {t: sum(1 for r in rs if r["type"] == t) for t in ["IMAGE", "CAROUSEL_ALBUM", "VIDEO"]}
    S[u] = dict(n=len(rs), likes=sum(L) / len(rs), com=sum(C) / len(rs), medv=st.median(V) if V else None,
                avgv=sum(V) / len(V) if V else None, types=types,
                er=(sum(L) + sum(C)) / len(rs) / FOL[u] * 100, first=min(r["ts"] for r in rs)[:10])

prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BL = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height

def bg(s, color=CREAM):
    f = s.background.fill; f.solid(); f.fore_color.rgb = color

def tb(s, x, y, w, h, text="", size=14, bold=False, color=INK, font=BF, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = s.shapes.add_textbox(x, y, w, h); tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05); tf.vertical_anchor = anchor
    lines = text if isinstance(text, list) else [text]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = ln; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = font
    return box

def bullets(s, x, y, w, h, items, size=13, color=INK, gap=4):
    box = s.shapes.add_textbox(x, y, w, h); tf = box.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        if isinstance(it, tuple):
            r = p.add_run(); r.text = "• " + it[0]; r.font.bold = True; r.font.size = Pt(size); r.font.color.rgb = PLUM; r.font.name = BF
            r = p.add_run(); r.text = " " + it[1]; r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = BF
        else:
            r = p.add_run(); r.text = "• " + it; r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = BF
    return box

def rect(s, x, y, w, h, fill, line=None):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line: sh.line.color.rgb = line; sh.line.width = Pt(0.75)
    else: sh.line.fill.background()
    sh.shadow.inherit = False
    return sh

page = [0]
def slide(title, kicker=None):
    s = prs.slides.add_slide(BL); bg(s); page[0] += 1
    rect(s, 0, 0, Inches(0.18), H, PLUM)
    if kicker: tb(s, Inches(0.6), Inches(0.35), Inches(10), Inches(0.3), kicker.upper(), 11, True, GOLD)
    tb(s, Inches(0.6), Inches(0.6), Inches(12.3), Inches(0.8), title, 28 if len(title) <= 52 else 21, True, PLUM, HF)
    tb(s, Inches(0.6), Inches(7.0), Inches(9), Inches(0.3), "Laporan Aktivitas Instagram WO Kompetitor · 29 Okt–27 Nov 2026 · Sumber: Supermetrics (Instagram Public Data)", 9, color=MUTED)
    tb(s, Inches(12.2), Inches(7.0), Inches(0.6), Inches(0.3), str(page[0]), 9, color=MUTED, align=PP_ALIGN.RIGHT)
    return s

def card(s, x, y, w, h, head, items, size=13.5):
    rect(s, x, y, w, h, WHITE, LINE)
    rect(s, x, y, w, Inches(0.06), GOLD)
    tb(s, x + Inches(0.15), y + Inches(0.12), w - Inches(0.3), Inches(0.4), head, 14, True, PLUM, HF)
    bullets(s, x + Inches(0.15), y + Inches(0.55), w - Inches(0.3), h - Inches(0.6), items, size)

def table(s, x, y, w, data, colw=None, size=11, rowh=0.36):
    nr, nc = len(data), len(data[0])
    t = s.shapes.add_table(nr, nc, x, y, w, Inches(rowh * nr)).table
    if colw:
        for i, cw in enumerate(colw): t.columns[i].width = Inches(cw)
    for i, row in enumerate(data):
        t.rows[i].height = Inches(rowh)
        for j, val in enumerate(row):
            c = t.cell(i, j); c.text = str(val)
            c.margin_left = c.margin_right = Inches(0.06); c.margin_top = c.margin_bottom = Inches(0.03)
            c.fill.solid(); c.fill.fore_color.rgb = PLUM if i == 0 else (ROSE if row[0] == "Ohana" else (WHITE if i % 2 else CREAM))
            for p in c.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size); r.font.name = BF
                    r.font.bold = (i == 0) or row[0] == "Ohana"
                    r.font.color.rgb = WHITE if i == 0 else INK
    return t

def fmt(n, d=0):
    if n is None: return "–"
    return f"{n:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")

# 1. COVER
s = prs.slides.add_slide(BL); bg(s, PLUM); page[0] += 1
rect(s, Inches(0.8), Inches(2.2), Inches(0.08), Inches(2.6), GOLD)
tb(s, Inches(1.1), Inches(1.6), Inches(11), Inches(0.4), "OHANA ENTERPRISE · RISET KOMPETITOR", 13, True, GOLD)
tb(s, Inches(1.1), Inches(2.2), Inches(11), Inches(1.8), ["Laporan Kegiatan", "WO Kompetitor di Instagram"], 44, True, WHITE, HF)
tb(s, Inches(1.1), Inches(4.0), Inches(11), Inches(0.9), "Jevahre · Alissha Bride · Premiere WO · Kara Brides · Luve Wedding, dibandingkan dengan Ohana", 18, color=RGBColor(0xEB, 0xDD, 0xE6))
tb(s, Inches(1.1), Inches(5.6), Inches(11), Inches(0.8), ["Periode data: 29 Oktober – 27 November 2026 (30 hari terakhir)", "Disusun 28 November 2026 · Data publik Instagram via Supermetrics"], 13, color=RGBColor(0xD9, 0xC6, 0xD3))

# 2. RINGKASAN
s = slide("Ringkasan: apa yang dilakukan kompetitor bulan ini", "Ringkasan eksekutif")
bullets(s, Inches(0.6), Inches(1.5), Inches(7.4), Inches(5.3), [
    ("Musim pameran & showcase.", "Semua WO kompetitor ikut atau bikin event: Wedding Market Balai Kartini (Alissha, juga Ohana), showcase di hotel (Luve di Mercure Batavia, Kara di HARRIS Puri & ibis Sunter, Premiere di DoubleTree Diponegoro 29 Nov), Jevahre ke Weddingku 4–6 Des."),
    ("Harga makin terbuka.", "Kara & Alissha memasang harga paket di caption (mis. All-In 146 jutaan 300 pax, Bridal 17,99 jt, venue mulai 84 jt). Bonusnya mirip: logam mulia, honeymoon Bali, cincin, sangjit gratis."),
    ("Tren “Stop the Wedding / in this economy”.", "Kara, Alissha, Premiere ikut tren ini. Reel Ohana versi tren ini jadi reel paling banyak ditonton bulan ini (31,7 rb views)."),
    ("Premiere paling kuat di Reels.", "Konten edukasi budget + BTS tim, posting hampir harian. Rata-rata like per post (71) setara Jevahre, padahal follower hanya 14 rb."),
    ("Ohana unggul volume & like.", "168 post, ±48 pernikahan dipublikasikan, rata-rata 153 like/post (tertinggi). Tapi rasio interaksi per follower paling rendah kedua, dan like foto turun di minggu 16–22 Nov."),
], 13.5, gap=8)
rect(s, Inches(8.4), Inches(1.5), Inches(4.3), Inches(5.2), PLUM)
tb(s, Inches(8.7), Inches(1.7), Inches(3.8), Inches(0.4), "ANGKA KUNCI 30 HARI", 11, True, GOLD)
kpis = [("463", "post dianalisis (6 akun)"), ("±48 vs ±25", "pernikahan dipublikasikan: Ohana vs 5 kompetitor"),
        ("153 vs 75", "rata-rata like/post: Ohana vs kompetitor terbaik (Jevahre)"), ("3 event", "kompetitor terjadwal 29 Nov – 13 Des")]
for i, (a, b) in enumerate(kpis):
    y = Inches(2.15 + i * 1.12)
    tb(s, Inches(8.7), y, Inches(3.8), Inches(0.55), a, 26, True, WHITE, HF)
    tb(s, Inches(8.7), y + Inches(0.52), Inches(3.8), Inches(0.5), b, 11.5, color=RGBColor(0xEB, 0xDD, 0xE6))

# 3. METODE
s = slide("Sumber data dan batasannya", "Metodologi")
card(s, Inches(0.6), Inches(1.5), Inches(6.0), Inches(5.2), "Yang dipakai", [
    "Supermetrics “Instagram Public Data” (Business Discovery), ditarik 28 Nov 2026.",
    "Semua post 6 akun dalam 30 hari terakhir: tanggal, jenis, caption, like, komentar, views Reels.",
    "Kegiatan, klien, venue, vendor, promo dan harga diambil dari isi caption (bukan tebakan).",
    "Jumlah follower diambil dari profil per 28 Nov 2026.",
    "Jam posting dibaca dalam zona Asia/Jakarta.",
])
card(s, Inches(6.9), Inches(1.5), Inches(5.8), Inches(5.2), "Yang tidak bisa diketahui", [
    "Iklan berbayar: data publik tidak menunjukkan apakah post di-boost. Yang ada hanya indikasi (views sangat tinggi dibanding like). Cek Meta Ad Library untuk memastikan.",
    "Story, Live dan highlight tidak ikut terambil.",
    "Views hanya tersedia untuk Reels; foto/carousel tidak punya data reach.",
    "Beberapa post menyembunyikan jumlah like (dicatat 0).",
    "Luve Wedding: data paling awal 4 Nov (tidak ada post 29 Okt–3 Nov yang terambil).",
    "Jumlah post Ohana & Jevahre termasuk grid 3 foto per pernikahan, jadi angka post lebih besar dari jumlah konten unik.",
])

# 4. SNAPSHOT TABLE
s = slide("Snapshot angka per akun", "Perbandingan")
data = [["Akun", "Follower", "Post 30 hr", "Foto", "Carousel", "Reels", "Avg like", "Avg komentar", "Median views Reels", "Interaksi/follower"]]
for u in ACC:
    d = S[u]; t = d["types"]
    data.append([LABEL[u], fmt(FOL[u]), d["n"], t["IMAGE"], t["CAROUSEL_ALBUM"], t["VIDEO"], fmt(d["likes"], 1),
                 fmt(d["com"], 1), fmt(d["medv"]) if S[u]["types"]["VIDEO"] > 1 else fmt(d["medv"]) + "*", ("<0,01" if d["er"] < 0.01 else fmt(d["er"], 2)) + "%"])
table(s, Inches(0.6), Inches(1.55), Inches(12.1), data, [1.7, 1.2, 1.05, 0.8, 1.0, 0.85, 1.05, 1.3, 1.65, 1.5], 12, 0.5)
bullets(s, Inches(0.6), Inches(5.3), Inches(12.1), Inches(1.6), [
    "Interaksi/follower = (rata-rata like + komentar per post) ÷ follower. Akun kecil seperti Premiere & Jevahre punya audiens yang jauh lebih aktif.",
    "Komentar sangat sedikit di semua akun (di bawah 2 per post). Percakapan kemungkinan pindah ke DM/WA.  *Kara Brides hanya punya 1 Reel.",
], 11.5, MUTED)

# 5. CHARTS
s = slide("Volume vs respons audiens", "Perbandingan")
cd = CategoryChartData(); cd.categories = [LABEL[u] for u in ACC]; cd.add_series("Post 30 hari", [S[u]["n"] for u in ACC])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.5), Inches(6.0), Inches(5.2), cd)
cd2 = CategoryChartData(); cd2.categories = [LABEL[u] for u in ACC]; cd2.add_series("Rata-rata like per post", [round(S[u]["likes"], 1) for u in ACC])
gf2 = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(6.9), Inches(1.5), Inches(5.8), Inches(5.2), cd2)
for g, ttl in [(gf, "Jumlah post (30 hari)"), (gf2, "Rata-rata like per post")]:
    ch = g.chart; ch.has_legend = False; ch.has_title = True
    ch.chart_title.text_frame.text = ttl
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14); ch.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = PLUM
    pl = ch.plots[0]; pl.gap_width = 60; pl.has_data_labels = True
    pl.data_labels.font.size = Pt(11); pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    ser = pl.series[0]
    for i, u in enumerate(ACC):
        pt = ser.points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = PLUM if u == "ohana_enterprise" else RGBColor(0xC9, 0xB3, 0xC2)
    ch.category_axis.tick_labels.font.size = Pt(11); ch.category_axis.reverse_order = True
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False

# 6-10 PER WO
def wo_slide(u, title, act, vendors, content, promo, strat, top):
    d = S[u]
    s = slide(title, f"Profil kompetitor · @{u}")
    # stat strip
    stats = [(fmt(FOL[u]), "follower"), (str(d["n"]), "post 30 hari"), (fmt(d["likes"], 1), "avg like/post"),
             (fmt(d["medv"]) if d["medv"] else "–", "median views Reels"), (("<0,01" if d["er"] < 0.01 else fmt(d["er"], 2)) + "%", "interaksi/follower")]
    for i, (a, b) in enumerate(stats):
        x = Inches(0.6 + i * 2.44)
        rect(s, x, Inches(1.45), Inches(2.3), Inches(0.85), WHITE, LINE)
        tb(s, x + Inches(0.12), Inches(1.47), Inches(2.1), Inches(0.45), a, 20, True, PLUM, HF)
        tb(s, x + Inches(0.12), Inches(1.92), Inches(2.1), Inches(0.3), b, 10, color=MUTED)
    card(s, Inches(0.6), Inches(2.5), Inches(4.0), Inches(4.35), "Kegiatan & klien", act, 13)
    card(s, Inches(4.75), Inches(2.5), Inches(4.0), Inches(2.1), "Pola konten", content, 12)
    card(s, Inches(4.75), Inches(4.75), Inches(4.0), Inches(2.1), "Vendor yang sering di-tag", vendors, 12)
    card(s, Inches(8.9), Inches(2.5), Inches(3.8), Inches(2.1), "Promo / iklan", promo, 12)
    card(s, Inches(8.9), Inches(4.75), Inches(3.8), Inches(2.1), "Strategi yang terbaca", strat, 12)
    return s

wo_slide("premiere_wo", "Premiere WO: Reels harian, edukasi budget, tim sebagai wajah brand",
    ["±11 pernikahan dipublikasikan, a.l. Fang Hong & Jessica (Ritz-Carlton Pacific Place), Aditya & Josephine (Pullman Jakarta Indonesia), Jason & Shella dan Hans & Elvina (Novotel BSD), Vieri & Flo dan Nicolas & Abigail (DoubleTree Kemayoran), Edwin & Stella (Thamrin Nine).",
     "Destination wedding di La Chapelle Bangkok (5 Nov).",
     "Event: Wedding Showcase bersama DoubleTree by Hilton Jakarta Diponegoro, Minggu 29 Nov 2026, Makara Ballroom, cicilan 0% kartu kredit BCA.",
     "Nama planner disebut di tiap post: jessicaogani, inereriani, gabriellajahja, yogietandana, jovancalii."],
    ["kairos_works (4x), bloomingtales_decor (3x), sasdesigns (3x), keysentertainment (3x), rrcakes, spectalighting, meemotret, irenedanielle, jeantirtamarta, royaltycake.id (2x)"],
    ["25 Reels + 8 carousel, hampir tiap hari (jam 14–16).", "Edukasi budget (buffet 300 tamu, additional vs hidden fee), BTS & humor kantor, highlight pernikahan."],
    ["Reel showcase DoubleTree (27 Nov): 132.311 views tapi hanya 15 like. Indikasi kuat di-boost (iklan), belum terkonfirmasi."],
    ["Membangun kepercayaan lewat tim & transparansi biaya. Konten tim/BTS jadi top post (POV WO 9,6 rb views; potluck kantor 8,7 rb)."],
    None)

wo_slide("alisshabride", "Alissha Bride: jadwal tetap jam 18.00, promo bulanan, venue of the month",
    ["5 pernikahan dipublikasikan: Wei & Margaret, Edward & Winny (prewed + wedding), Risardi & Elois, Kevin & Shervia, Handy & Caroline. Semua memakai ALL IN PACKAGE.",
     "Event: Wedding Market Fair, Balai Kartini 30 Okt–1 Nov (live report 3 hari). Ulang tahun Alissha Bride & Ibu Yenti (29 Okt).",
     "Venue of the Month Nov: Ritz-Carlton Mega Kuningan (mulai 170 jt), Hotel Manhattan (96 jt), Hotel Ciputra (84 jt), min. 100 pax."],
    ["Caption tidak mencantumkan vendor luar. Semua layanan in-house (bridal, makeup, foto, dekor) sebagai All-In Package."],
    ["64 post: 36 Reels + 28 foto. Foto pernikahan tiap hari pukul 18.00 dengan caption puitis.", "Reels tips: memilih vendor, gown sangjit, diet, hujan di outdoor, 'dapat apa dengan 5,5 jt / 15 jt'."],
    ["Bridal Package 17,999 jt + cashback 1 jt.", "Bonus deal All-In Nov: logam mulia / tiket Jakarta–Bali / honeymoon 3D2N / open trip, cashback s/d 10 jt."],
    ["Follower terbesar (485 rb) tapi respons rendah (15 like/post). Andalkan promo harga & konsistensi jadwal. Reel emosional/tren (6–7 rb views) jauh lebih baik dari reel tips (±1 rb)."],
    None)

wo_slide("jevahre.enterprise", "Jevahre: sedikit post, tapi engagement per follower paling tinggi",
    ["3 pernikahan: Michael & Brenda (Hermina Grand Ballroom), Willy & Acen (Aston Simatupang), Dewanto & Vinka (Swiss-Belhotel Serpong). Tiap pernikahan dipecah jadi grid 3 carousel.",
     "Event: ikut pameran Weddingku, 4–6 Des 2026, NICE PIK 2 Hall 8, booth A59 & A61, bersama satupictura & solobaru.tailor.",
     "Seri “Koko Mei-mei”: perkenalan CEO & COO (kakak-adik) dan episode bersama staf."],
    ["joelledecoration, rrcakes, biehintailor, entertainment.matthew, fendi_wedding_car (masing-masing 2x); juga ariespangestu, satupictura, kianphotomorphosis, kyriawedding.id, velibridalandcouture"],
    ["17 post: 9 carousel, 5 Reels, 3 foto. Mayoritas Selasa (9 post), jam 13–15.", "CTA tetap: konsultasi gratis + nomor admin."],
    ["Tidak ada harga di caption. Promo lewat ajakan ke booth Weddingku. Iklan: tidak diketahui."],
    ["Personal branding founder + dokumentasi rapi. Carousel pernikahan Swiss-Belhotel Serpong dapat 489 like (top post)."],
    None)

wo_slide("karabrides", "Kara Brides: hard selling paket + konten relatable",
    ["Tidak ada nama klien/pernikahan spesifik di caption. Fokus jualan paket & inspirasi.",
     "Event: Wedding Open House “Unfiltered Love” di HARRIS Puri Mansion (15 Nov); “The Wedding Edit” x ibis Styles Jakarta Sunter, Crystal Ballroom (28 Nov), dengan food tasting & doorprize cincin berlian."],
    ["Tidak ada vendor yang di-tag di caption (positioning bridal + WO in-house)."],
    ["28 post, 25 di antaranya carousel. Hanya 1 Reel.", "Selang-seling: poster promo dan meme bride-to-be (“the economy is testing us”, “reconsider this wedding”) yang dapat like terbanyak (231 & 126)."],
    ["All-In 146 jutaan / 300 pax + sangjit, honeymoon Bali, cincin, prewed Bandung gratis.", "All-In mulai 86,9 jt (s/d 30 Nov); Blessing 25,988 jt; Lovember 15,5 jt."],
    ["Bermain di harga & urgensi (“limited slots”). Poster promo justru dapat like rendah (3–45); meme relatable yang mengangkat akun."],
    None)

wo_slide("luvewedding", "Luve Wedding: banjir Reels per pernikahan + showcase sendiri",
    ["6 pernikahan: Kevin & Sandra (Royal Palm), Gerson & Adela (Basilea Convention), Calvin & Amelia (Orchid Function Hall), Yudha & Merry (Santika Premiere Slipi), Sandi & Aknes (Orchardz Industri), Marsel & Cintya (HARRIS Puri Mansion).",
     "Event: Luve Wedding Showcase di Mercure Jakarta Batavia (7 Nov). Berikutnya LWS di Hotel Millenium, Minggu 13 Des 2026, gratis masuk, makan & konsultasi."],
    ["ardi_floristy_decoration, mybridebyrudyli, solobaru.tailor, memorypictures_id, pearlessphotography, floristimmanuel, honeycards, bkrentcar, rrcakes, double.u.cake, luve.entertainment (in-house)"],
    ["153 post, 145 Reels. Satu pernikahan diunggah 15–30 Reels sekaligus dalam 1–2 jam (paling banyak Kamis).", "Median views hanya 640 per Reel."],
    ["Paket per venue (“paket Hotel Royal Palm”, dll.) + nomor WA Lia. Iklan: tidak diketahui."],
    ["Volume tinggi tapi tiap Reel tenggelam. Kuat di jaringan venue & vendor (lebih dari 25 vendor di-tag saat showcase)."],
    None)

# 11. OHANA
s = slide("Ohana bulan ini: volume dan like tertinggi", "Pembanding · @ohana_enterprise")
d = S["ohana_enterprise"]
card(s, Inches(0.6), Inches(1.5), Inches(6.0), Inches(5.3), "Yang sudah berjalan baik", [
    "168 post, ±48 pernikahan dipublikasikan, jauh di atas gabungan 5 kompetitor (±25).",
    "Rata-rata 153 like/post; foto pernikahan rata-rata 190 like, carousel 288 like (5 post).",
    "Reels terbanyak ditonton: tren “stop the wedding” (31,7 rb), venue Tavia Heritage (31,6 rb), Thank You Couples (25,2 rb), Technical Meeting (16,6 rb), POV WO on duty (17,2 rb), venue mewah (15,6 rb).",
    "Ekosistem in-house terlihat: ohana.bridal, ohana_entertainment, ohana.pictures.",
    "Kegiatan: booth Wedding Market (D4), Open House Luxus Peony, Open House 15 Nov, promo Judika untuk wedding Jan 2027, seri Talk with Vendor.",
])
card(s, Inches(6.9), Inches(1.5), Inches(5.8), Inches(5.3), "Yang perlu diperhatikan", [
    "Interaksi per follower 0,04%, jauh di bawah Premiere (0,51%) dan Jevahre (0,47%).",
    "Rata-rata like turun dari 215 (2–8 Nov) ke 82 (16–22 Nov), lalu naik lagi ke 132 (23–27 Nov).",
    "70% konten berupa foto dokumentasi dengan format caption yang sama (daftar vendor). Edukasi & personal tim masih sedikit.",
    "Reels Ohana rata-rata hanya 42 like walau views tinggi: penonton belum terdorong berinteraksi.",
    "Belum ada harga/paket yang tampil di feed, sementara Kara & Alissha agresif dengan harga.",
])

# 12. EVENT CALENDAR
s = slide("Kalender event & promo kompetitor", "Kegiatan")
ev = [["Tanggal", "WO", "Kegiatan", "Lokasi / detail"],
      ["30 Okt – 1 Nov", "Alissha (dan Ohana)", "Wedding Market Fair", "Balai Kartini; promo All-In anniversary"],
      ["5 Nov", "Premiere", "Destination wedding", "La Chapelle Bangkok"],
      ["7 Nov", "Luve", "Luve Wedding Showcase", "Mercure Jakarta Batavia, test food"],
      ["15 Nov", "Kara", "Open House “Unfiltered Love”", "HARRIS Café, HARRIS Puri Mansion"],
      ["28 Nov", "Kara", "“The Wedding Edit”", "Crystal Ballroom, ibis Styles Jakarta Sunter"],
      ["29 Nov (akan datang)", "Premiere", "Wedding Showcase", "Makara Ballroom, DoubleTree Diponegoro; cicilan 0% BCA"],
      ["4–6 Des (akan datang)", "Jevahre", "Pameran Weddingku", "NICE PIK 2 Hall 8, booth A59 & A61"],
      ["13 Des (akan datang)", "Luve", "Showcase LWS", "Hotel Millenium, Jakarta Pusat"],
      ["s/d 30 Nov", "Kara", "Batas promo All-In 86,9 jt", "Gratis crew meal & cincin berlian"]]
table(s, Inches(0.6), Inches(1.5), Inches(12.1), ev, [2.2, 2.2, 3.3, 4.4], 12, 0.5)

# 13. PROMO TABLE
s = slide("Harga & promo yang terlihat di caption", "Promo")
pr = [["WO", "Paket / promo", "Harga", "Bonus"],
      ["Kara Brides", "All-In 300 pax (open house HARRIS Puri)", "146 jutaan", "Sangjit, honeymoon Bali, cincin, prewed Bandung"],
      ["Kara Brides", "All-In Wedding Package", "mulai 86,9 jt", "Crew meal & cincin berlian (s/d 30 Nov)"],
      ["Kara Brides", "Blessing Ceremony / Lovember", "25,988 jt / 15,5 jt", "Gown & suit prewed gratis (Lovember)"],
      ["Alissha Bride", "Bridal Package Nov", "17,999 jt", "Cashback 1 jt"],
      ["Alissha Bride", "All-In: Ritz-Carlton MK / Manhattan / Ciputra", "170 / 96 / 84 jt (min. 100 pax)", "LM / tiket Bali / honeymoon / open trip, cashback s/d 10 jt"],
      ["Premiere WO", "Showcase DoubleTree Diponegoro", "tidak disebut", "Cicilan 0% BCA, benefit partner"],
      ["Luve Wedding", "Paket per venue", "tidak disebut", "Gratis masuk, makan & konsultasi di showcase"],
      ["Jevahre", "Konsultasi gratis", "tidak disebut", "–"]]
table(s, Inches(0.6), Inches(1.5), Inches(12.1), pr, [1.8, 3.7, 2.6, 4.0], 12, 0.52)
tb(s, Inches(0.6), Inches(6.3), Inches(12), Inches(0.5), "Pola bonus yang sama di hampir semua WO: honeymoon Bali, logam mulia/cincin, sangjit gratis, cashback. Ohana bisa bersaing di nilai layanan, bukan hanya diskon.", 12, color=MUTED)

# 14. VENDOR OVERLAP
s = slide("Vendor yang juga bekerja dengan kompetitor", "Vendor")
card(s, Inches(0.6), Inches(1.5), Inches(6.0), Inches(5.3), "Vendor Ohana yang juga dipakai kompetitor", [
    ("rrcakes:", "Jevahre, Premiere, Luve"),
    ("joelledecoration:", "Jevahre, Luve (showcase)"),
    ("entertainment.matthew:", "Jevahre"),
    ("double.u.cake, breadseason, libra.cake:", "Luve, Jevahre"),
    ("ardi_floristy_decoration, alfakreasi_decoration:", "Luve"),
    ("creativofashiondesign, sasdesigns, irenedanielle:", "Luve, Premiere"),
    ("kianphotomorphosis, velibridalandcouture, pizzarotailor:", "Jevahre"),
    ("sandjajacatering, nonarumahpengantin, sanggarriasindah, evergreenbridal:", "Luve"),
], 14)
card(s, Inches(6.9), Inches(1.5), Inches(5.8), Inches(5.3), "Artinya untuk Ohana", [
    "Vendor yang sama dipakai banyak WO, jadi pembeda Ohana bukan di daftar vendor, tapi di pengalaman & tim.",
    "Alissha Bride muncul sebagai vendor bridal di salah satu pernikahan Ohana (Antonius & Michelle, 5 Nov). Hubungan kompetitor sekaligus partner.",
    "premiereentertainment_ juga dipakai Ohana di 2 pernikahan.",
    "Peluang: seri “Talk with Vendor” Ohana bisa diperluas dengan vendor yang banyak dipakai (rrcakes, joelledecoration) untuk konten kolaborasi yang tampil di dua akun.",
], 14)

# 15. CONTENT TRENDS
s = slide("Format konten yang paling berhasil bulan ini", "Insight konten")
top = [["Format", "Contoh terbaik (akun)", "Hasil"],
       ["Tren “stop the wedding / in this economy”", "Ohana: reel tren stop the wedding", "31.695 views"],
       ["Venue tour", "Ohana: The Tavia Heritage", "31.551 views"],
       ["POV / BTS tim WO", "Premiere: “POV: your WO speaks your language”", "9.610 views · 205 like"],
       ["Aktivitas kantor / humor tim", "Premiere: potluck huruf depan nama", "8.733 views · 197 like"],
       ["Momen emosional keluarga", "Alissha: bride & keponakan", "6.376 views (rata-rata akun ±2 rb)"],
       ["Meme relatable bride-to-be", "Kara: “reconsider this wedding”", "231 like (rata-rata akun 41)"],
       ["Carousel pernikahan (grid)", "Jevahre: Swiss-Belhotel Serpong", "489 like"],
       ["Edukasi budget", "Premiere: buffet 300 tamu / additional fee", "4,8 rb & 3,3 rb views"],
       ["Poster promo harga", "Kara / Alissha", "3–45 like (terendah)"]]
table(s, Inches(0.6), Inches(1.5), Inches(12.1), top, [3.6, 5.3, 3.2], 12, 0.5)

# 16. REKOMENDASI
s = slide("Rekomendasi untuk Ohana (Desember)", "Rekomendasi")
recs = [
    ("1. Jawab kalender event kompetitor.", "Premiere 29 Nov, Jevahre 4–6 Des, Luve 13 Des. Siapkan konten open house / konsultasi Ohana di minggu yang sama, ajak RSVP lebih awal."),
    ("2. Seri edukasi budget mingguan.", "Format yang terbukti di Premiere: 1 Reel/minggu soal budget, jumlah tamu, all-in vs terpisah. Ohana sudah mulai (post all-in 27 Nov), tinggal konsisten."),
    ("3. Tampilkan tim & planner.", "Jadikan tim wajah brand (POV WO on duty Ohana sudah 17 rb views). Sebut nama PIC di caption pernikahan seperti Premiere."),
    ("4. Perbanyak venue tour & trend-jacking.", "Dua format ini memberi views tertinggi Ohana (31 rb+). Targetkan 2 venue tour per minggu."),
    ("5. Ubah sebagian grid foto jadi carousel + pertanyaan.", "Carousel Ohana rata-rata 288 like vs foto 190 (sampel kecil, 5 post). Akhiri caption dengan pertanyaan untuk menaikkan komentar."),
    ("6. Paket harga 'mulai dari' yang elegan.", "Lawan narasi diskon Kara/Alissha dengan nilai layanan + harga awal yang jelas (bisa pakai materi Paket Nikah Akhir Tahun)."),
    ("7. Cek iklan kompetitor.", "Buka Meta Ad Library untuk premiere_wo & alisshabride. Reel showcase Premiere (132 rb views, 15 like) kemungkinan besar di-boost."),
]
bullets(s, Inches(0.6), Inches(1.5), Inches(12.1), Inches(5.4), recs, 13.5, gap=9)

# 17. LAMPIRAN
s = slide("Lampiran: tautan top post", "Lampiran")
links = []
for u in ACC:
    rs = [r for r in rows if r["user"] == u]
    bl = max(rs, key=lambda r: r["likes"] or 0)
    vs = [r for r in rs if r["views"]]
    bv = max(vs, key=lambda r: r["views"]) if vs else None
    links.append([LABEL[u], f"{bl['likes']} like · {bl['ts'][:10]}", bl["link"],
                  f"{fmt(bv['views'])} views" if bv else "–", bv["link"] if bv else "–"])
table(s, Inches(0.6), Inches(1.5), Inches(12.1), [["Akun", "Like terbanyak", "Link", "Views terbanyak", "Link"]] + links,
      [1.6, 1.9, 3.5, 1.5, 3.6], 10.5, 0.55)

prs.save(OUT)
print("saved", OUT, page[0], "slides")
