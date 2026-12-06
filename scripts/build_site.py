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
 "en": {"brand":"Deepaw", "genre":"One-hand digging arcade", "tag":"Dig deep, little mole.", "desc":"Guide a little mole through five columns of earth. Choose left, down, or right, break rocks, collect gems, and keep ahead of the soil above.", "how":"How to play", "journal":"Journal", "privacy":"Privacy Policy", "terms":"Terms of Use", "menu":"Menu", "empty":"The first field note is in the works.", "play":"Web play is not available yet. Deepaw is being made for iOS and Android.", "privacy_body":"The website stores your selected language in this browser. GitHub Pages hosts this website and may record visitor IP addresses in security logs. The game stores your best depth and fossil discoveries on your device. The 1.0 game is planned to have no ads or purchases.", "terms_body":"Deepaw is an arcade game in development. The planned 1.0 version is free to play, with no ads or purchases. Game details and availability may change before release."},
 "ko": {"brand":"꾹꾹 땅굴", "genre":"한 손 아케이드 굴착 게임", "tag":"깊이 파고들어요, 아기 두더지.", "desc":"다섯 칸 땅굴에서 아기 두더지를 이끌어요. 왼쪽·아래·오른쪽을 골라 파고, 바위를 깨고, 보석을 모아 위에서 따라오는 흙더미를 피하세요.", "how":"노는 법", "journal":"제작 저널", "privacy":"개인정보처리방침", "terms":"이용약관", "menu":"메뉴", "empty":"첫 제작 기록을 준비하고 있어요.", "play":"웹 플레이는 아직 제공하지 않아요. Deepaw는 iOS와 Android용으로 제작 중이에요.", "privacy_body":"웹사이트는 선택한 언어를 이 브라우저에 저장합니다. GitHub Pages가 사이트를 호스팅하며 보안 로그에 방문자 IP 주소를 기록할 수 있습니다. 게임은 최고 깊이와 화석 발견 기록을 기기에 저장합니다. 1.0은 광고와 구매 없이 제공할 예정입니다.", "terms_body":"Deepaw는 개발 중인 아케이드 게임입니다. 계획 중인 1.0은 광고와 구매 없이 무료로 플레이할 수 있습니다. 출시 전 게임 정보와 제공 여부가 바뀔 수 있습니다."},
}

TRANSLATIONS = {
 "de":("Tief graben, kleiner Maulwurf.","Ein Einhand-Grabspiel","Spielanleitung","Tagebuch","Datenschutz","Nutzungsbedingungen","Menü","Der erste Eintrag ist in Arbeit.","Webspiel ist noch nicht verfügbar. Deepaw entsteht für iOS und Android.","Führe einen kleinen Maulwurf durch fünf Erdsäulen. Wähle links, unten oder rechts, zerbrich Steine, sammle Edelsteine und bleib der Erde über dir voraus.","Die Website speichert die gewählte Sprache in diesem Browser. GitHub Pages hostet die Website und kann IP-Adressen in Sicherheitsprotokollen speichern. Das Spiel speichert Besttiefe und Fossilienfunde auf dem Gerät. Version 1.0 soll ohne Werbung und Käufe erscheinen.","Deepaw ist ein Arcade-Spiel in Entwicklung. Version 1.0 soll kostenlos und ohne Werbung oder Käufe spielbar sein. Angaben und Verfügbarkeit können sich vor der Veröffentlichung ändern."),
 "es":("Excava hondo, pequeño topo.","Arcade de excavación con una mano","Cómo jugar","Diario","Privacidad","Condiciones de uso","Menú","La primera nota está en preparación.","El juego web aún no está disponible. Deepaw se está creando para iOS y Android.","Guía a un pequeño topo por cinco columnas de tierra. Elige izquierda, abajo o derecha, rompe rocas, recoge gemas y no dejes que la tierra de arriba te alcance.","El sitio guarda el idioma elegido en este navegador. GitHub Pages aloja el sitio y puede registrar direcciones IP en sus registros de seguridad. El juego guarda en el dispositivo la mejor profundidad y los fósiles descubiertos. La versión 1.0 está prevista sin anuncios ni compras.","Deepaw es un arcade en desarrollo. La versión 1.0 prevista será gratuita, sin anuncios ni compras. Los detalles y la disponibilidad pueden cambiar antes del lanzamiento."),
 "fr":("Creuse profond, petite taupe.","Arcade de creusement à une main","Comment jouer","Journal","Confidentialité","Conditions d’utilisation","Menu","La première note est en préparation.","Le jeu web n’est pas encore disponible. Deepaw est en développement pour iOS et Android.","Guide une petite taupe à travers cinq colonnes de terre. Choisis gauche, bas ou droite, brise les roches, ramasse les gemmes et garde une longueur d’avance sur la terre au-dessus.","Le site enregistre la langue choisie dans ce navigateur. GitHub Pages héberge le site et peut consigner les adresses IP dans ses journaux de sécurité. Le jeu enregistre la meilleure profondeur et les fossiles découverts sur l’appareil. La version 1.0 est prévue sans publicité ni achat.","Deepaw est un jeu d’arcade en développement. La version 1.0 prévue sera gratuite, sans publicité ni achat. Les détails et la disponibilité peuvent changer avant la sortie."),
 "id":("Gali lebih dalam, tikus tanah kecil.","Arkade menggali satu tangan","Cara bermain","Jurnal","Privasi","Ketentuan penggunaan","Menu","Catatan pertama sedang disiapkan.","Permainan web belum tersedia. Deepaw sedang dibuat untuk iOS dan Android.","Pandu tikus tanah kecil melewati lima kolom tanah. Pilih kiri, bawah, atau kanan, pecahkan batu, kumpulkan permata, dan jangan sampai tertinggal dari tanah di atas.","Situs menyimpan bahasa pilihan di browser ini. GitHub Pages menghosting situs dan dapat mencatat alamat IP dalam log keamanan. Game menyimpan kedalaman terbaik dan fosil temuan di perangkat. Versi 1.0 direncanakan tanpa iklan atau pembelian.","Deepaw adalah game arkade yang sedang dikembangkan. Versi 1.0 direncanakan gratis dimainkan tanpa iklan atau pembelian. Detail dan ketersediaan dapat berubah sebelum rilis."),
 "ja":("深く掘ろう、小さなモグラ。","片手で遊ぶ穴掘りアーケード","遊び方","開発日誌","プライバシーポリシー","利用規約","メニュー","最初の記事を準備中です。","ウェブ版はまだ遊べません。Deepaw は iOS と Android 向けに開発中です。","5 列の土を小さなモグラと掘り進みましょう。左・下・右を選び、岩を砕き、宝石を集めて、上から迫る土に追いつかれないように。","このウェブサイトは選択した言語をこのブラウザーに保存します。GitHub Pages がサイトをホストし、セキュリティログに IP アドレスを記録する場合があります。ゲームは最高到達深度と化石の発見記録を端末に保存します。1.0 は広告や購入なしで提供する予定です。","Deepaw は開発中のアーケードゲームです。1.0 は広告や購入なしで無料プレイできる予定です。リリース前に内容や提供状況が変わる場合があります。"),
 "pt-BR":("Cave fundo, pequena toupeira.","Arcade de escavação com uma mão","Como jogar","Diário","Privacidade","Termos de uso","Menu","A primeira nota está sendo preparada.","O jogo para web ainda não está disponível. Deepaw está sendo feito para iOS e Android.","Guie uma pequena toupeira por cinco colunas de terra. Escolha esquerda, baixo ou direita, quebre rochas, colete gemas e não deixe a terra de cima alcançar você.","O site salva o idioma escolhido neste navegador. O GitHub Pages hospeda o site e pode registrar endereços IP em logs de segurança. O jogo salva no dispositivo a melhor profundidade e os fósseis descobertos. A versão 1.0 está planejada sem anúncios ou compras.","Deepaw é um jogo arcade em desenvolvimento. A versão 1.0 planejada será gratuita, sem anúncios ou compras. Detalhes e disponibilidade podem mudar antes do lançamento."),
 "th":("ขุดให้ลึกนะ เจ้าตุ่นน้อย","เกมอาร์เคดขุดดินด้วยมือเดียว","วิธีเล่น","บันทึกการพัฒนา","นโยบายความเป็นส่วนตัว","ข้อกำหนดการใช้งาน","เมนู","กำลังเตรียมบันทึกแรก","เกมบนเว็บยังไม่พร้อมให้เล่น Deepaw กำลังพัฒนาสำหรับ iOS และ Android","พาเจ้าตุ่นน้อยขุดผ่านดินห้าแถว เลือกซ้าย ล่าง หรือขวา ทุบหิน เก็บอัญมณี และอย่าให้ดินด้านบนตามทัน","เว็บไซต์บันทึกภาษาที่เลือกไว้ในเบราว์เซอร์นี้ GitHub Pages ให้บริการโฮสต์และอาจบันทึก IP ในบันทึกความปลอดภัย เกมบันทึกความลึกสูงสุดและฟอสซิลที่ค้นพบไว้ในอุปกรณ์ โดยมีแผนให้เวอร์ชัน 1.0 ไม่มีโฆษณาหรือการซื้อ","Deepaw เป็นเกมอาร์เคดที่กำลังพัฒนา โดยมีแผนให้เวอร์ชัน 1.0 เล่นฟรี ไม่มีโฆษณาหรือการซื้อ รายละเอียดและการให้บริการอาจเปลี่ยนแปลงก่อนเปิดตัว"),
 "tr":("Derine kaz, küçük köstebek.","Tek elle kazı arcade oyunu","Nasıl oynanır","Günlük","Gizlilik","Kullanım koşulları","Menü","İlk not hazırlanıyor.","Web oyunu henüz kullanılamıyor. Deepaw iOS ve Android için geliştiriliyor.","Küçük bir köstebeği beş toprak sütunundan geçir. Sol, aşağı ya da sağı seç, kayaları kır, mücevherleri topla ve üstteki toprağın sana yetişmesine izin verme.","Site, seçtiğiniz dili bu tarayıcıda saklar. GitHub Pages siteyi barındırır ve güvenlik günlüklerinde IP adreslerini kaydedebilir. Oyun en iyi derinliği ve bulunan fosilleri cihazda saklar. 1.0 sürümünün reklamsız ve satın alımsız olması planlanıyor.","Deepaw geliştirilmekte olan bir arcade oyunudur. Planlanan 1.0 sürümü ücretsiz, reklamsız ve satın alımsız olacaktır. Ayrıntılar ve kullanılabilirlik yayın öncesinde değişebilir."),
 "vi":("Đào sâu nhé, chuột chũi nhỏ.","Trò chơi đào đất arcade bằng một tay","Cách chơi","Nhật ký","Quyền riêng tư","Điều khoản sử dụng","Menu","Ghi chú đầu tiên đang được chuẩn bị.","Trò chơi web chưa có sẵn. Deepaw đang được phát triển cho iOS và Android.","Dẫn chú chuột chũi nhỏ qua năm cột đất. Chọn trái, xuống hoặc phải, đập đá, nhặt ngọc và đừng để đất phía trên đuổi kịp.","Trang web lưu ngôn ngữ đã chọn trong trình duyệt này. GitHub Pages lưu trữ trang và có thể ghi địa chỉ IP vào nhật ký bảo mật. Trò chơi lưu độ sâu tốt nhất và hóa thạch đã tìm thấy trên thiết bị. Phiên bản 1.0 dự kiến không có quảng cáo hoặc giao dịch mua.","Deepaw là trò chơi arcade đang được phát triển. Phiên bản 1.0 dự kiến miễn phí, không quảng cáo hoặc giao dịch mua. Chi tiết và tình trạng phát hành có thể thay đổi trước khi ra mắt."),
 "zh-Hant":("挖深一點，小鼴鼠。","單手挖掘街機遊戲","遊戲方式","開發日誌","隱私權政策","使用條款","選單","第一篇紀錄正在準備中。","網頁版尚未開放遊玩。Deepaw 正在為 iOS 與 Android 開發。","帶領小鼴鼠挖過五道土層。選擇左、下或右，敲碎岩石、收集寶石，別讓上方的泥土追上你。","本網站會在此瀏覽器儲存所選語言。GitHub Pages 負責託管網站，安全記錄可能包含訪客 IP 位址。遊戲會在裝置儲存最深紀錄與化石發現。1.0 預計不含廣告或付費項目。","Deepaw 是開發中的街機遊戲。預計 1.0 可免費遊玩，且不含廣告或付費項目。正式推出前，內容與供應情況可能變更。"),
}

def copy_for(lang):
    if lang in COPY: return COPY[lang]
    tag, genre, how, journal_title, privacy, terms, menu, empty, play, desc, privacy_body, terms_body = TRANSLATIONS[lang]
    return {"brand":"Deepaw", "genre":genre, "tag":tag, "desc":desc, "how":how, "journal":journal_title, "privacy":privacy, "terms":terms, "menu":menu, "empty":empty, "play":play, "privacy_body":privacy_body, "terms_body":terms_body}

def route(lang, page=""):
    prefix = "" if lang == "en" else lang + "/"
    return "/" + prefix + (page + "/" if page else "")

def page_html(lang, page, c, posts=None):
    posts = posts or {}
    slug = page.removeprefix("journal/") if page.startswith("journal/") else None
    title = c["brand"] if page == "" else (posts[slug][lang]["title"] if slug in posts else {"play":c["how"],"journal":c["journal"],"privacy":c["privacy"],"terms":c["terms"]}[page])
    desc = c["desc"] if page == "" else title + " · " + c["brand"]
    urls = {code: BASE + route(code,page) for code in languages.SUPPORTED}
    alternates = seo.alternate_links(urls, urls["en"])
    options = "".join(f'<option value="{route(code,page)}"{" selected" if code==lang else ""}>{esc(languages.NAMES[code])}</option>' for code in languages.SUPPORTED)
    navigation = "".join(f'<a href="{route(lang,p)}">{esc(label)}</a>' for p,label in (("play",c["how"]),("journal",c["journal"]),("privacy",c["privacy"]),("terms",c["terms"])))
    if page == "":
        body = f'<section class="hero"><div><p class="eyebrow">{esc(c["genre"])}</p><h1>{esc(c["tag"])}</h1><p>{esc(c["desc"])}</p><a class="button" href="{route(lang,"play")}">{esc(c["how"])}</a></div><div class="art-placeholder" aria-label="Deepaw art placeholder"><span>◌</span><small>DEEPAW · ART PREVIEW</small></div></section><section class="facts"><h2>{esc(c["how"])}</h2><ul><li>↙ &nbsp; ↓ &nbsp; ↘</li><li>5 columns · rocks · gems</li><li>Fields → clay → fossils → caves → magma → crystals</li></ul></section>'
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
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{esc(seo.meta_desc(desc))}"><meta name="theme-color" content="#efe7d3"><meta property="og:type" content="website"><meta property="og:title" content="{esc(title)} · Deepaw"><meta property="og:description" content="{esc(seo.meta_desc(desc))}"><meta property="og:image" content="{BASE}/assets/og-image.png?v={og}"><meta name="twitter:card" content="summary_large_image"><link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png?v={favicon}"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v={apple}"><title>{esc(title)} · Deepaw</title><link rel="canonical" href="{urls[lang]}">{alternates}<link rel="stylesheet" href="/assets/site.css?v={css}"><script src="/assets/site.js?v={js}" defer></script></head><body><header><a class="brand" href="{route(lang)}">● DEEPAW</a><nav>{navigation}</nav><label class="sr-only" for="language">Language</label><select id="language">{options}</select></header><main>{body}</main><footer><span>ipe Studio</span>{navigation}</footer></body></html>'''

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
