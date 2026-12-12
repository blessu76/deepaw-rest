#!/usr/bin/env python3
"""Build Deepaw's deterministic, multilingual GitHub Pages site."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "vendor"))
from ipe_web_kit import ASSETS, journal, languages, seo
from ipe_web_kit.seo import esc

DOMAIN = "deepaw.ipe.rest"
BASE = f"https://{DOMAIN}"
CONTACT = "ipe.haven@gmail.com"
PAGES = ("", "play", "journal", "privacy", "terms")
LEGAL = json.loads((ROOT / "content/legal.json").read_text(encoding="utf-8"))

COPY = {
 "en": {"brand":"Deepaw", "genre":"One-hand digging arcade", "tag":"Dig deep, little mole.", "desc":"Guide a little mole through five columns of earth. Choose left, down, or right, break rocks, collect gems, and keep ahead of the soil above.", "how":"How to play", "journal":"Journal", "privacy":"Privacy Policy", "terms":"Terms of Use", "menu":"Menu", "empty":"The first field note is in the works.", "play":"Web play is not available yet. Deepaw is being made for iOS and Android.", "facts":"5 columns · rocks · gems", "layers":"Fields → clay → fossils → caves → magma → crystals"},
 "ko": {"brand":"꾹꾹 땅굴", "genre":"한 손 아케이드 굴착 게임", "tag":"깊이 파고들어요, 아기 두더지.", "desc":"다섯 칸 땅굴에서 아기 두더지를 이끌어요. 왼쪽·아래·오른쪽을 골라 파고, 바위를 깨고, 보석을 모아 위에서 따라오는 흙더미를 피하세요.", "how":"노는 법", "journal":"제작 저널", "privacy":"개인정보처리방침", "terms":"이용약관", "menu":"메뉴", "empty":"첫 제작 기록을 준비하고 있어요.", "play":"웹 플레이는 아직 제공하지 않아요. Deepaw는 iOS와 Android용으로 제작 중이에요.", "facts":"다섯 칸 · 바위 · 보석", "layers":"밭 → 진흙 → 화석 → 동굴 → 마그마 → 수정"},
}

TRANSLATIONS = {
 "de":("Tief graben, kleiner Maulwurf.","Ein Einhand-Grabspiel","Spielanleitung","Tagebuch","Datenschutz","Nutzungsbedingungen","Menü","Der erste Eintrag ist in Arbeit.","Webspiel ist noch nicht verfügbar. Deepaw entsteht für iOS und Android.","Führe einen kleinen Maulwurf durch fünf Erdsäulen. Wähle links, unten oder rechts, zerbrich Steine, sammle Edelsteine und bleib der Erde über dir voraus.","5 Spalten · Steine · Edelsteine","Felder → Lehm → Fossilien → Höhlen → Magma → Kristalle"),
 "es":("Excava hondo, pequeño topo.","Arcade de excavación con una mano","Cómo jugar","Diario","Privacidad","Condiciones de uso","Menú","La primera nota está en preparación.","El juego web aún no está disponible. Deepaw se está creando para iOS y Android.","Guía a un pequeño topo por cinco columnas de tierra. Elige izquierda, abajo o derecha, rompe rocas, recoge gemas y no dejes que la tierra de arriba te alcance.","5 columnas · rocas · gemas","Campos → arcilla → fósiles → cuevas → magma → cristales"),
 "fr":("Creuse profond, petite taupe.","Arcade de creusement à une main","Comment jouer","Journal","Confidentialité","Conditions d’utilisation","Menu","La première note est en préparation.","Le jeu web n’est pas encore disponible. Deepaw est en développement pour iOS et Android.","Guide une petite taupe à travers cinq colonnes de terre. Choisis gauche, bas ou droite, brise les roches, ramasse les gemmes et garde une longueur d’avance sur la terre au-dessus.","5 colonnes · roches · gemmes","Champs → argile → fossiles → grottes → magma → cristaux"),
 "id":("Gali lebih dalam, tikus tanah kecil.","Arkade menggali satu tangan","Cara bermain","Jurnal","Privasi","Ketentuan penggunaan","Menu","Catatan pertama sedang disiapkan.","Permainan web belum tersedia. Deepaw sedang dibuat untuk iOS dan Android.","Pandu tikus tanah kecil melewati lima kolom tanah. Pilih kiri, bawah, atau kanan, pecahkan batu, kumpulkan permata, dan jangan sampai tertinggal dari tanah di atas.","5 kolom · batu · permata","Ladang → tanah liat → fosil → gua → magma → kristal"),
 "ja":("深く掘ろう、小さなモグラ。","片手で遊ぶ穴掘りアーケード","遊び方","開発日誌","プライバシーポリシー","利用規約","メニュー","最初の記事を準備中です。","ウェブ版はまだ遊べません。Deepaw は iOS と Android 向けに開発中です。","5 列の土を小さなモグラと掘り進みましょう。左・下・右を選び、岩を砕き、宝石を集めて、上から迫る土に追いつかれないように。","5 列 · 岩 · 宝石","畑 → 粘土 → 化石 → 洞窟 → マグマ → 水晶"),
 "pt-BR":("Cave fundo, pequena toupeira.","Arcade de escavação com uma mão","Como jogar","Diário","Privacidade","Termos de uso","Menu","A primeira nota está sendo preparada.","O jogo para web ainda não está disponível. Deepaw está sendo feito para iOS e Android.","Guie uma pequena toupeira por cinco colunas de terra. Escolha esquerda, baixo ou direita, quebre rochas, colete gemas e não deixe a terra de cima alcançar você.","5 colunas · rochas · gemas","Campos → argila → fósseis → cavernas → magma → cristais"),
 "th":("ขุดให้ลึกนะ เจ้าตุ่นน้อย","เกมอาร์เคดขุดดินด้วยมือเดียว","วิธีเล่น","บันทึกการพัฒนา","นโยบายความเป็นส่วนตัว","ข้อกำหนดการใช้งาน","เมนู","กำลังเตรียมบันทึกแรก","เกมบนเว็บยังไม่พร้อมให้เล่น Deepaw กำลังพัฒนาสำหรับ iOS และ Android","พาเจ้าตุ่นน้อยขุดผ่านดินห้าคอลัมน์ เลือกซ้าย ล่าง หรือขวา ทุบหิน เก็บอัญมณี และอย่าให้ดินด้านบนตามทัน","5 คอลัมน์ · หิน · อัญมณี","ทุ่ง → ดินเหนียว → ฟอสซิล → ถ้ำ → แมกมา → คริสตัล"),
 "tr":("Derine kaz, küçük köstebek.","Tek elle kazı arcade oyunu","Nasıl oynanır","Günlük","Gizlilik","Kullanım koşulları","Menü","İlk not hazırlanıyor.","Web oyunu henüz kullanılamıyor. Deepaw iOS ve Android için geliştiriliyor.","Küçük bir köstebeği beş toprak sütunundan geçir. Sol, aşağı ya da sağı seç, kayaları kır, mücevherleri topla ve üstteki toprağın sana yetişmesine izin verme.","5 sütun · kayalar · mücevherler","Tarlalar → kil → fosiller → mağaralar → magma → kristaller"),
 "vi":("Đào sâu nhé, chuột chũi nhỏ.","Trò chơi đào đất arcade bằng một tay","Cách chơi","Nhật ký","Quyền riêng tư","Điều khoản sử dụng","Menu","Ghi chú đầu tiên đang được chuẩn bị.","Trò chơi web chưa có sẵn. Deepaw đang được phát triển cho iOS và Android.","Dẫn chú chuột chũi nhỏ qua năm cột đất. Chọn trái, xuống hoặc phải, đập đá, nhặt ngọc và đừng để đất phía trên đuổi kịp.","5 cột · đá · ngọc","Cánh đồng → đất sét → hóa thạch → hang → dung nham → pha lê"),
 "zh-Hant":("挖深一點，小鼴鼠。","單手挖掘街機遊戲","遊戲方式","開發日誌","隱私權政策","使用條款","選單","第一篇紀錄正在準備中。","網頁版尚未開放遊玩。Deepaw 正在為 iOS 與 Android 開發。","帶領小鼴鼠挖過五條通道。選擇左、下或右，敲碎岩石、收集寶石，別讓上方的泥土追上你。","5 條通道 · 岩石 · 寶石","田野 → 黏土 → 化石 → 洞穴 → 岩漿 → 水晶"),
}

ART_ALT = {
 "en":"Deepaw art placeholder",
 "ko":"꾹꾹 땅굴 임시 그림",
 "ja":"Deepaw 仮アート",
 "zh-Hant":"Deepaw 臨時插圖",
 "es":"Ilustración provisional de Deepaw",
 "pt-BR":"Arte provisória de Deepaw",
 "fr":"Illustration provisoire de Deepaw",
 "de":"Vorläufige Deepaw-Grafik",
 "id":"Gambar sementara Deepaw",
 "th":"ภาพชั่วคราวของ Deepaw",
 "vi":"Hình tạm thời của Deepaw",
 "tr":"Deepaw geçici görseli",
}
ART_GLYPH = ('<svg viewBox="0 0 100 100" aria-hidden="true">'
 '<circle cx="50" cy="50" r="34" fill="none" stroke="currentColor" stroke-width="6" '
 'stroke-linecap="round" stroke-dasharray="11 9"/></svg>')

def copy_for(lang):
    if lang in COPY: return COPY[lang]
    tag, genre, how, journal_title, privacy, terms, menu, empty, play, desc, facts, layers = TRANSLATIONS[lang]
    return {"brand":"Deepaw", "genre":genre, "tag":tag, "desc":desc, "how":how, "journal":journal_title, "privacy":privacy, "terms":terms, "menu":menu, "empty":empty, "play":play, "facts":facts, "layers":layers}

def route(lang, page=""):
    prefix = "" if lang == "en" else lang + "/"
    return "/" + prefix + (page + "/" if page else "")

def page_html(lang, page, c, posts=None):
    posts = posts or {}
    slug = page.removeprefix("journal/") if page.startswith("journal/") else None
    title = c["brand"] if page == "" else (posts[slug][lang]["title"] if slug in posts else {"play":c["how"],"journal":c["journal"],"privacy":c["privacy"],"terms":c["terms"]}[page])
    full_title = title if title == "Deepaw" else title + " · Deepaw"
    desc = c["desc"] if page == "" else title + " · " + c["brand"]
    urls = {code: BASE + route(code,page) for code in languages.SUPPORTED}
    alternates = seo.alternate_links(urls, urls["en"])
    options = "".join(f'<option value="{route(code,page)}"{" selected" if code==lang else ""}>{esc(languages.NAMES[code])}</option>' for code in languages.SUPPORTED)
    navigation = "".join(f'<a href="{route(lang,p)}">{esc(label)}</a>' for p,label in (("play",c["how"]),("journal",c["journal"]),("privacy",c["privacy"]),("terms",c["terms"])))
    if page == "":
        body = f'<section class="hero"><div><p class="eyebrow">{esc(c["genre"])}</p><h1>{esc(c["tag"])}</h1><p>{esc(c["desc"])}</p><a class="button" href="{route(lang,"play")}">{esc(c["how"])}</a></div><div class="art-placeholder" role="img" aria-label="{esc(ART_ALT[lang])}">{ART_GLYPH}<small>DEEPAW · ART PREVIEW</small></div></section><section class="facts"><h2>{esc(c["how"])}</h2><ul><li>↙ &nbsp; ↓ &nbsp; ↘</li><li>{esc(c["facts"])}</li><li>{esc(c["layers"])}</li></ul></section>'
    elif page == "play": body = f'<article class="document"><h1>{esc(title)}</h1><p>{esc(c["play"])}</p></article>'
    elif page == "journal":
        cards = "".join(f'<li><a href="{route(lang,"journal/"+post_slug)}"><h2>{esc(post[lang]["title"])}</h2><p>{esc(post[lang]["summary"])}</p></a></li>' for post_slug,post in posts.items())
        body = f'<article class="document"><h1>{esc(title)}</h1>{"<ul>"+cards+"</ul>" if cards else "<p>"+esc(c["empty"])+"</p>"}</article>'
    elif slug:
        edition = posts[slug][lang]
        paragraphs = edition["body"] if isinstance(edition["body"],list) else [edition["body"]]
        body = f'<article class="document"><h1>{esc(title)}</h1><p>{esc(edition["summary"])}</p>{"".join("<p>"+esc(p)+"</p>" for p in paragraphs)}</article>'
    else:
        sections = LEGAL[lang][page]
        rendered = "".join(f'<h2>{esc(heading)}</h2><p>{esc(paragraph)}</p>' for heading, paragraph in sections)
        effective = f'<p class="effective">{esc(LEGAL[lang]["effective"])}</p>'
        body = f'<article class="document"><h1>{esc(title)}</h1>{effective}{rendered}<h2>{esc(LEGAL[lang]["contact_title"])}</h2><p><a href="mailto:{CONTACT}">{CONTACT}</a></p></article>'
    js = hashlib.sha256((ROOT / "assets/site.js").read_bytes()).hexdigest()[:12]
    css = hashlib.sha256((ROOT / "assets/site.css").read_bytes()).hexdigest()[:12]
    og = hashlib.sha256((ROOT / "public/assets/og-image.png").read_bytes()).hexdigest()[:12]
    favicon = hashlib.sha256((ROOT / "public/assets/favicon-32.png").read_bytes()).hexdigest()[:12]
    apple = hashlib.sha256((ROOT / "public/assets/apple-touch-icon.png").read_bytes()).hexdigest()[:12]
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{esc(seo.meta_desc(desc))}"><meta name="theme-color" content="#efe7d3"><meta property="og:type" content="website"><meta property="og:title" content="{esc(full_title)}"><meta property="og:description" content="{esc(seo.meta_desc(desc))}"><meta property="og:image" content="{BASE}/assets/og-image.png?v={og}"><meta name="twitter:card" content="summary_large_image"><link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png?v={favicon}"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v={apple}"><title>{esc(full_title)}</title><link rel="canonical" href="{urls[lang]}">{alternates}<link rel="stylesheet" href="/assets/site.css?v={css}"><script src="/assets/site.js?v={js}" defer></script></head><body><header><a class="brand" href="{route(lang)}">● DEEPAW</a><nav>{navigation}</nav><label class="sr-only" for="language">Language</label><select id="language">{options}</select></header><main>{body}</main><footer><span>ipe Studio</span>{navigation}</footer></body></html>'''

def not_found_html():
    c = copy_for("en")
    js = hashlib.sha256((ROOT / "assets/site.js").read_bytes()).hexdigest()[:12]
    css = hashlib.sha256((ROOT / "assets/site.css").read_bytes()).hexdigest()[:12]
    favicon = hashlib.sha256((ROOT / "public/assets/favicon-32.png").read_bytes()).hexdigest()[:12]
    apple = hashlib.sha256((ROOT / "public/assets/apple-touch-icon.png").read_bytes()).hexdigest()[:12]
    navigation = "".join(f'<a href="{route("en",p)}">{esc(label)}</a>' for p,label in (("play",c["how"]),("journal",c["journal"]),("privacy",c["privacy"]),("terms",c["terms"])))
    body = f'<article class="document"><h1>Page not found</h1><p>That page has dug itself away. Head back to the surface and keep exploring.</p><p><a class="button" href="/">Back to the home page</a></p></article>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{esc(seo.meta_desc("Page not found · Deepaw"))}"><meta name="theme-color" content="#efe7d3"><meta name="robots" content="noindex"><title>Page not found · Deepaw</title><link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png?v={favicon}"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v={apple}"><link rel="stylesheet" href="/assets/site.css?v={css}"><script src="/assets/site.js?v={js}" defer></script></head><body><header><a class="brand" href="/">● DEEPAW</a><nav>{navigation}</nav></header><main>{body}</main><footer><span>ipe Studio</span>{navigation}</footer></body></html>'''

def expected_files():
    # Keep every draft out of the generated site until all locale editions pass
    # the kit's Iris reviewer and date gate. The current journal has no stories.
    drafts = {}
    for path in sorted((ROOT / "content/journal").glob("*.json")):
        drafts[path.stem] = json.loads(path.read_text(encoding="utf-8"))["editions"]
    editions = {
        slug: {lang: {**edition, "url": BASE + route(lang, "journal/" + slug)} for lang, edition in post.items()}
        for slug, post in drafts.items()
    }
    published = journal.publishable(editions)
    files = {"assets/site.css":(ROOT/"assets/site.css").read_bytes(), "assets/site.js":(ROOT/"assets/site.js").read_bytes(), "assets/favicon-32.png":(ROOT/"public/assets/favicon-32.png").read_bytes(), "assets/apple-touch-icon.png":(ROOT/"public/assets/apple-touch-icon.png").read_bytes(), "assets/og-image.png":(ROOT/"public/assets/og-image.png").read_bytes(), "CNAME":(DOMAIN+"\n").encode(), ".nojekyll":b""}
    entries=[]
    for lang in languages.SUPPORTED:
        c=copy_for(lang)
        for page in PAGES:
            path=route(lang,page)[1:]+"index.html"
            files[path]=page_html(lang,page,c,published).encode()
            entries.append(f'<url><loc>{BASE}/{path.removesuffix("index.html")}</loc></url>')
        for slug in published:
            page="journal/"+slug
            path=route(lang,page)[1:]+"index.html"
            files[path]=page_html(lang,page,c,published).encode()
    for slug,localized in published.items():
        entries.append(journal.sitemap_entry(localized))
    files["sitemap.xml"]=('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'+''.join(entries)+'</urlset>\n').encode()
    files["robots.txt"]=(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n").encode()
    files["404.html"]=not_found_html().encode()
    return files

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--check",action="store_true"); check=parser.parse_args().check
    files=expected_files(); stale={p.relative_to(PUBLIC).as_posix() for p in PUBLIC.rglob("*") if p.is_file()}-files.keys()
    if check:
        stale |= {name for name,data in files.items() if not (PUBLIC/name).is_file() or (PUBLIC/name).read_bytes()!=data}
        if stale:
            for name in sorted(stale): print("생성물 불일치 "+name,file=sys.stderr)
            return 1
    else:
        for name,data in files.items():
            path=PUBLIC/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
        for name in stale: (PUBLIC/name).unlink()
    print(f"공개 파일 {len(files)}개 {'검증' if check else '생성'}"); return 0
if __name__ == "__main__": sys.exit(main())
