/* ipe_web_kit consent — cookie consent banner (CMP) for static sites. No server, no paid service. DRAFT — pending legal review.
 * Markup comes from ipe_web_kit.consent.script():
 *   <script src="…/ipe-consent.js" defer data-ipe-consent data-lang data-ga4="G-…" data-pixel="…" data-privacy="/privacy/"></script>
 * and ipe_web_kit.consent.head() puts ipe-consent-boot.js (Consent Mode v2 defaults) inline at the very top of <head>.
 * Rule: GA4 — where consent may be required (EEA·UK·CH, or the region cannot be told) it is NOT loaded until "Accept all"; elsewhere it loads and follows Google's region defaults.
 * Meta Pixel — has no Consent Mode, so in EVERY region it is NOT loaded until "Accept all" (a site with data-pixel shows the banner everywhere).
 * Region = browser time zone + navigator.languages region subtag (best effort, no network call, not a legal geo-block); unknown → show the banner.
 * Storage: one localStorage key `ipe_consent` = {"v":1,"a":0|1,"t":<ms>} (a: 1 accepted all, 0 rejected). Text via textContent only. */
(function () {
  'use strict';
  var KEY = 'ipe_consent', VER = 1, MAX_AGE = 365 * 86400000;  // keep KEY/VER in sync with ipe_web_kit/consent.py
  var EEA = ['AT','BE','BG','HR','CY','CZ','DK','EE','FI','FR','DE','GR','HU','IE','IT','LV','LT','LU','MT','NL','PL','PT','RO','SK','SI','ES','SE','IS','LI','NO','GB','CH'];  // keep in sync with consent.REGIONS
  // Time zones that clearly are NOT in the consent region. Anything else (Europe/*, Atlantic/*, UTC, empty…) is treated as "may need consent".
  var OUTSIDE = /^(America|Asia|Australia|Pacific|Indian|Antarctica)\/|^Africa\/(?!Ceuta)|^Atlantic\/(Bermuda|Cape_Verde|South_Georgia|St_Helena|Stanley)$/;
  // Zones inside the consent region even though their area prefix is "outside": Cyprus + EU / French overseas territories (GDPR applies). Tested first.
  var INSIDE = /^Asia\/(Nicosia|Famagusta)$|^America\/(Martinique|Guadeloupe|Cayenne|St_Barthelemy|Marigot|Miquelon)$|^Indian\/(Reunion|Mayotte|Kerguelen)$|^Pacific\/(Tahiti|Marquesas|Gambier|Noumea|Wallis)$/;
  var T = {
    en: { msg: 'We use cookies for analytics and ad measurement. Choose whether to allow them — you can change this any time.', accept: 'Accept all', reject: 'Reject', privacy: 'Privacy policy', reopen: 'Cookie settings', label: 'Cookie consent' },
    ko: { msg: '방문 통계와 광고 측정을 위해 쿠키를 사용합니다. 허용 여부를 선택해 주세요. 언제든 바꿀 수 있습니다.', accept: '모두 허용', reject: '거부', privacy: '개인정보처리방침', reopen: '쿠키 설정', label: '쿠키 동의' },
    ja: { msg: 'アクセス解析と広告効果の測定にクッキーを使用します。許可するかどうかをお選びください。いつでも変更できます。', accept: 'すべて許可', reject: '拒否', privacy: 'プライバシーポリシー', reopen: 'クッキー設定', label: 'クッキーの同意' },
    'zh-Hans': { msg: '我们使用 Cookie 进行流量分析与广告效果衡量。请选择是否允许，之后可随时更改。', accept: '全部允许', reject: '拒绝', privacy: '隐私政策', reopen: 'Cookie 设置', label: 'Cookie 同意' },
    'zh-Hant': { msg: '我們使用 Cookie 進行流量分析與廣告成效衡量。請選擇是否允許，之後可隨時變更。', accept: '全部允許', reject: '拒絕', privacy: '隱私權政策', reopen: 'Cookie 設定', label: 'Cookie 同意' },
    es: { msg: 'Usamos cookies para analítica y medición de anuncios. Elige si las permites; puedes cambiarlo en cualquier momento.', accept: 'Aceptar todo', reject: 'Rechazar', privacy: 'Política de privacidad', reopen: 'Configurar cookies', label: 'Consentimiento de cookies' },
    'pt-BR': { msg: 'Usamos cookies para análise de acessos e medição de anúncios. Escolha se deseja permitir; você pode mudar a qualquer momento.', accept: 'Aceitar tudo', reject: 'Recusar', privacy: 'Política de privacidade', reopen: 'Configurações de cookies', label: 'Consentimento de cookies' },
    fr: { msg: 'Nous utilisons des cookies pour mesurer l’audience et la performance des publicités. Choisissez de les autoriser ou non ; vous pouvez changer d’avis à tout moment.', accept: 'Tout accepter', reject: 'Refuser', privacy: 'Politique de confidentialité', reopen: 'Paramètres des cookies', label: 'Consentement aux cookies' },
    de: { msg: 'Wir verwenden Cookies für Reichweiten- und Werbemessung. Entscheiden Sie, ob Sie sie zulassen – Sie können dies jederzeit ändern.', accept: 'Alle akzeptieren', reject: 'Ablehnen', privacy: 'Datenschutzerklärung', reopen: 'Cookie-Einstellungen', label: 'Cookie-Einwilligung' },
    id: { msg: 'Kami memakai cookie untuk analitik dan pengukuran iklan. Pilih apakah Anda mengizinkannya; Anda dapat mengubahnya kapan saja.', accept: 'Izinkan semua', reject: 'Tolak', privacy: 'Kebijakan privasi', reopen: 'Pengaturan cookie', label: 'Persetujuan cookie' },
    th: { msg: 'เราใช้คุกกี้เพื่อวิเคราะห์การเข้าชมและวัดผลโฆษณา โปรดเลือกว่าจะอนุญาตหรือไม่ คุณเปลี่ยนได้ตลอดเวลา', accept: 'อนุญาตทั้งหมด', reject: 'ปฏิเสธ', privacy: 'นโยบายความเป็นส่วนตัว', reopen: 'ตั้งค่าคุกกี้', label: 'ความยินยอมคุกกี้' },
    vi: { msg: 'Chúng tôi dùng cookie để phân tích lượt truy cập và đo lường quảng cáo. Hãy chọn cho phép hay không; bạn có thể thay đổi bất cứ lúc nào.', accept: 'Chấp nhận tất cả', reject: 'Từ chối', privacy: 'Chính sách quyền riêng tư', reopen: 'Cài đặt cookie', label: 'Đồng ý cookie' },
    tr: { msg: 'Ziyaret analizi ve reklam ölçümü için çerez kullanıyoruz. İzin verip vermeyeceğinizi seçin; istediğiniz zaman değiştirebilirsiniz.', accept: 'Tümünü kabul et', reject: 'Reddet', privacy: 'Gizlilik politikası', reopen: 'Çerez ayarları', label: 'Çerez onayı' },
    ar: { msg: 'نستخدم ملفات تعريف الارتباط لتحليل الزيارات وقياس فعالية الإعلانات. يُرجى اختيار ما إذا كنت توافق على ذلك، ويمكنك تغيير اختيارك في أي وقت.', accept: 'السماح بالكل', reject: 'رفض', privacy: 'سياسة الخصوصية', reopen: 'إعدادات ملفات تعريف الارتباط', label: 'الموافقة على ملفات تعريف الارتباط' }
  };

  var script = document.querySelector('script[data-ipe-consent]');
  if (!script) return;
  var GA4 = script.getAttribute('data-ga4') || '', PIXEL = script.getAttribute('data-pixel') || '', PRIVACY = script.getAttribute('data-privacy') || '';
  if (!/^G-[A-Z0-9]{4,12}$/.test(GA4)) GA4 = '';
  if (!/^[0-9]{8,20}$/.test(PIXEL)) PIXEL = '';
  if (!/^(\/[^\/\\\s]\S*|\/|https:\/\/\S+)$/.test(PRIVACY)) PRIVACY = '';
  if (typeof window.gtag !== 'function') { window.dataLayer = window.dataLayer || []; window.gtag = function () { window.dataLayer.push(arguments); }; }

  var mem = null;  // fallback when localStorage is blocked: the choice still holds for this page
  function read() {
    var raw = null, d;
    try { raw = localStorage.getItem(KEY); } catch (e) { return mem; }
    if (!raw) return mem;
    try { d = JSON.parse(raw); } catch (e) { return null; }
    if (!d || d.v !== VER || (d.a !== 0 && d.a !== 1) || typeof d.t !== 'number' || Date.now() - d.t > MAX_AGE) return null;  // old version / expired → ask again
    return d;
  }
  function write(a) {
    var d = { v: VER, a: a, t: Date.now() };
    mem = d;
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) {}
    return d;
  }

  function pickLang() {
    var raw = String(script.getAttribute('data-lang') || document.documentElement.lang || ''), l = raw.toLowerCase().replace('_', '-'), base = l.split('-')[0], k;
    for (k in T) if (k.toLowerCase() === l) return k;
    if (base === 'zh') return /^zh-(tw|hk|mo|hant)/.test(l) ? 'zh-Hant' : 'zh-Hans';  // zh·zh-CN·zh-SG → Simplified; zh-TW·zh-HK·zh-MO·zh-Hant* → Traditional
    if (base === 'pt') return 'pt-BR';
    return T[base] ? base : 'en';
  }
  var L = T[pickLang()];

  function needsConsent() {
    var tz = '', langs = [], i, m;
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    try { langs = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language]).filter(Boolean); } catch (e) {}
    for (i = 0; i < langs.length; i++) {
      m = /^[a-z]{2,3}(?:-[A-Za-z]{4})?-([A-Za-z]{2})$/i.exec(String(langs[i]));
      if (m && EEA.indexOf(m[1].toUpperCase()) >= 0) return true;
    }
    if (INSIDE.test(tz)) return true;
    return !OUTSIDE.test(tz);  // outside zone → no banner · Europe/*, UTC, empty, unknown → banner
  }

  var loaded = false, pixelLoaded = false;  // loaded = GA4 side (also the "tags ran" flag for withdrawal)
  function inject(src) {
    var s = document.createElement('script');
    s.async = true; s.src = src;
    (document.head || document.documentElement).appendChild(s);
  }
  function loadGA() {
    if (loaded) return;
    loaded = true;
    if (GA4) {
      gtag('js', new Date());
      gtag('config', GA4);
      inject('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(GA4));
    }
  }
  function loadPixel() {  // only ever called after the visitor pressed "Accept all" (or a stored accept)
    if (pixelLoaded || !PIXEL) return;
    pixelLoaded = true;
    var n = window.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
    if (!window._fbq) window._fbq = n;
    n.push = n; n.loaded = true; n.version = '2.0'; n.queue = [];
    window.fbq('init', PIXEL);
    window.fbq('track', 'PageView');
    inject('https://connect.facebook.net/en_US/fbevents.js');
  }
  function setConsent(v) {
    var s = v ? 'granted' : 'denied';
    gtag('consent', 'update', { ad_storage: s, ad_user_data: s, ad_personalization: s, analytics_storage: s });
  }
  // Cookies a withdrawal clears. Domain is not known in advance (GA writes .example.com), so try no domain, the host, and every parent suffix.
  function dropCookies() {
    var host = '', parts, doms = [''], i, names, j, k, name;
    try { host = String(location.hostname || ''); } catch (e) {}
    if (host && !/^[0-9.]+$/.test(host) && host.indexOf(':') < 0) {
      parts = host.split('.');
      for (i = 0; i <= parts.length - 2; i++) { doms.push(parts.slice(i).join('.')); doms.push('.' + parts.slice(i).join('.')); }
    }
    try {
      names = document.cookie.split(';');
      for (j = 0; j < names.length; j++) {
        name = names[j].split('=')[0].replace(/^\s+|\s+$/g, '');
        if (!(name === '_ga' || name.indexOf('_ga_') === 0 || name === '_gid' || name === '_fbp')) continue;
        for (k = 0; k < doms.length; k++) document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + (doms[k] ? '; domain=' + doms[k] : '');
      }
    } catch (e) {}
  }
  function apply(a) {
    if (a === 1) {
      setConsent(true);
      if (GA4) window['ga-disable-' + GA4] = false;
      if (pixelLoaded && typeof window.fbq === 'function') window.fbq('consent', 'grant');
      loadGA();
      loadPixel();
    } else {
      setConsent(false);
      if (loaded || pixelLoaded) {  // withdrawn after tags already ran in this page: tell them, stop GA, and drop the cookies we can reach (reload to fully unload the scripts)
        if (GA4 && loaded) window['ga-disable-' + GA4] = true;
        if (pixelLoaded && typeof window.fbq === 'function') window.fbq('consent', 'revoke');
        dropCookies();
      }
    }
  }

  var box = null, opener = null;
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function onKey(e) { if (e && (e.key === 'Escape' || e.key === 'Esc')) close(); }  // Esc = no choice made: nothing is stored, the banner returns on the next visit
  function close() {
    if (!box) return;
    if (box.parentNode) box.parentNode.removeChild(box);
    box = null;
    document.removeEventListener('keydown', onKey);
    try { document.body.style.paddingBottom = ''; } catch (e) {}
    if (opener && opener.focus) { try { opener.focus(); } catch (e) {} }  // reopened from a footer button: focus goes back there
    opener = null;
  }
  function choose(a) { write(a); apply(a); close(); }
  function open(from) {
    if (box) return;
    opener = from || null;
    box = el('div', 'ipe-consent');
    box.setAttribute('role', 'region');  // non-modal banner: the page stays usable behind it, so not role=dialog / aria-modal
    box.setAttribute('aria-label', L.label);
    box.setAttribute('aria-describedby', 'ipe-consent-msg');
    box.setAttribute('tabindex', '-1');
    var p = el('p', 'ipe-consent__msg', L.msg + ' ');
    p.id = 'ipe-consent-msg';
    if (PRIVACY) {
      var a = el('a', 'ipe-consent__link', L.privacy);
      a.href = PRIVACY;
      p.appendChild(a);
    }
    var row = el('div', 'ipe-consent__row');
    var rej = el('button', 'ipe-consent__btn', L.reject), acc = el('button', 'ipe-consent__btn', L.accept);  // same class, same weight: refusing is as easy as accepting
    rej.type = 'button'; acc.type = 'button';
    rej.addEventListener('click', function () { choose(0); });
    acc.addEventListener('click', function () { choose(1); });
    row.appendChild(rej); row.appendChild(acc);
    box.appendChild(p); box.appendChild(row);
    document.body.appendChild(box);
    try { document.body.style.paddingBottom = box.offsetHeight + 'px'; } catch (e) {}  // the banner must not hide the end of the page
    document.addEventListener('keydown', onKey);
    if (from) { try { box.focus(); } catch (e) {} }  // focus moves only when the visitor asked for it; a first-visit banner never steals focus
  }

  document.addEventListener('click', function (e) {
    var n = e.target;
    while (n && n.getAttribute) {
      if (n.getAttribute('data-ipe-consent-open') !== null) { if (e.preventDefault) e.preventDefault(); open(n); return; }
      n = n.parentNode;
    }
  });
  // Fill link labels the site left empty (<button data-ipe-consent-open></button>).
  function labels() {
    var list = document.querySelectorAll('[data-ipe-consent-open]'), i;
    for (i = 0; i < list.length; i++) if (!list[i].textContent) list[i].textContent = L.reopen;
  }

  window.IpeConsent = { open: function () { open(document.activeElement || null); }, state: function () { var d = read(); return d ? d.a : null; }, needsConsent: needsConsent };

  function start() {
    labels();
    var d = read();
    if (d) { apply(d.a); return; }  // returning visitor: the stored choice applies, no banner
    // Clearly outside EEA·UK·CH: GA4 loads; consent state is whatever ipe-consent-boot.js set (global default granted, EEA region default denied).
    // We never send a consent *update* on our own — only the visitor's click does.
    // GA4-only site: no banner, GA4 loads. A Pixel site always shows the banner — the Pixel waits for "Accept all" even here (time zone can't tell the IP region).
    if (!needsConsent()) { loadGA(); if (!PIXEL) return; }
    open(null);  // consent region or unknown: nothing loads until "Accept all"
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
