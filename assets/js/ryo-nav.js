// 各アプリのサブサイト共通: ヘッダーに「Ryo-Lab. ロゴ（トップへ）」と「同社の他のアプリ」を足す。
// 使い方: 各ページの </body> の前で <script src="../assets/js/ryo-nav.js" defer></script> を読み込む。
// 既存の <nav> の構造（.nav-logo と .nav-links）に後から差し込むので、アプリごとの HTML は変えない。
(function () {
  'use strict';
  var script = document.currentScript;
  if (!script) return;
  var root = new URL('../../', script.src).href; // サイトのトップ（assets/js/ryo-nav.js の 2 つ上）

  // slug, 日本語名, 英語名, アイコン
  var APPS = [
    ['haguiku', 'はぐ育', 'Haguiku', 'assets/haguiku/icon.png'],
    ['scorevault', 'ScoreVault', 'ScoreVault', 'assets/icons/scorevault_icon.svg'],
    ['cloudkata', 'CloudKata', 'CloudKata', 'assets/icons/cloudkata_icon.svg'],
    ['boxprofit', 'BoxProfit', 'BoxProfit', 'assets/boxprofit/icon.png'],
    ['giftlog', 'GiftLog', 'GiftLog', 'assets/icons/giftlog_icon.svg'],
    ['fitmap', 'FitMap', 'FitMap', 'assets/icons/fitmap_icon.svg'],
    ['nexusdiary', 'NexusDiary', 'NexusDiary', 'assets/nexusdiary/icon.png'],
    ['towerclimb', 'タワクライム', 'TowerClimb', 'assets/towerclimb/icon.png'],
    ['starpuzzle', 'StarPuzzle', 'StarPuzzle', 'assets/starpuzzle/icon.png'],
    ['pickandblade', 'ツルハシとツルギ', 'Pick and Blade', 'assets/pickandblade/icon.png'],
    ['minetownworks', '鉱山町の工房', 'Mine Town Works', 'assets/minetownworks/icon.png'],
    ['tsuridayori', '釣りだより', 'TsuriDayori', 'assets/tsuridayori/icon.png'],
    ['polomusubi', 'ポロとむすびの迷宮', 'PoloMusubi', 'assets/polomusubi/icon.png']
  ];

  var en = document.documentElement.getAttribute('data-lang') === 'en';
  var T = en
    ? { home: 'Ryo-Lab. home', more: 'Other apps by Ryo-Lab.', all: 'See all apps' }
    : { home: 'Ryo-Lab. トップへ', more: '同社の他のアプリ', all: 'すべてのアプリを見る' };

  var m = location.pathname.match(/\/([^/]+)\/[^/]*$/);
  var current = m ? m[1] : '';

  var css =
    '.rl-brand{display:flex;align-items:center;gap:.6rem;flex-shrink:0;min-width:0}' +
    '.rl-home{display:inline-flex;flex-shrink:0;line-height:0;border-radius:8px;transition:transform .2s,opacity .2s}' +
    '.rl-home:hover{transform:scale(1.06);opacity:.9}' +
    '.rl-home img{width:34px;height:34px;border-radius:8px;display:block;background:#fff}' +
    '.rl-more{position:relative;display:inline-block}' +
    '.rl-more-btn{font:inherit;font-size:.82rem;color:#94a3b8;background:none;border:1px solid currentColor;border-radius:999px;padding:.3rem .8rem;cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:.35rem;opacity:.9}' +
    '.rl-more-btn:hover,.rl-more.open .rl-more-btn{opacity:1;color:var(--primary-light,#a5b4fc)}' +
    '.rl-more-btn::after{content:"";width:.42em;height:.42em;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg) translateY(-2px);transition:transform .2s}' +
    '.rl-more.open .rl-more-btn::after{transform:rotate(225deg)}' +
    '.rl-panel{display:none;position:absolute;right:0;top:calc(100% + 10px);z-index:200;width:max-content;min-width:230px;max-height:min(70vh,520px);overflow-y:auto;padding:.4rem;background:var(--bg,#0f172a);border:1px solid var(--glass-border,rgba(148,163,184,.3));border-radius:12px;box-shadow:0 12px 32px rgba(0,0,0,.28)}' +
    '.rl-more.open .rl-panel{display:block}' +
    '.rl-panel a{display:flex!important;align-items:center;gap:.65rem;padding:.45rem .6rem!important;border-radius:8px;white-space:nowrap}' +
    '.rl-panel a img{width:24px;height:24px;border-radius:6px;object-fit:contain;flex-shrink:0}' +
    '.rl-panel .rl-all{margin-top:.25rem;border-top:1px solid var(--glass-border,rgba(148,163,184,.3));border-radius:0 0 8px 8px;font-size:.78rem!important}' +
    '@media(max-width:768px){' +
    '.rl-more{display:block;width:100%}' +
    '.rl-more-btn{width:100%;justify-content:space-between;border-radius:8px;padding:.6rem .5rem;font-size:.9rem}' +
    '.rl-panel{position:static;width:100%;min-width:0;max-height:none;margin-top:.4rem;box-shadow:none}' +
    '}';

  function build() {
    var nav = document.querySelector('nav');
    var logo = nav && nav.querySelector('.nav-logo');
    if (!nav || !logo || nav.querySelector('.rl-brand')) return;

    var style = document.createElement('style');
    style.textContent = css;
    document.head.appendChild(style);

    // ロゴ（トップへ）を、アプリ名の左に並べる
    var brand = document.createElement('div');
    brand.className = 'rl-brand';
    var home = document.createElement('a');
    home.className = 'rl-home';
    home.href = root;
    home.setAttribute('aria-label', T.home);
    home.title = T.home;
    var img = document.createElement('img');
    img.src = root + 'assets/logo_light.png';
    img.alt = 'Ryo-Lab.';
    img.width = 34;
    img.height = 34;
    home.appendChild(img);
    logo.parentNode.insertBefore(brand, logo);
    brand.appendChild(home);
    brand.appendChild(logo);

    // 同社の他のアプリ（展開式）
    var links = nav.querySelector('.nav-links');
    if (!links) return;
    var more = document.createElement('div');
    more.className = 'rl-more';
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'rl-more-btn';
    btn.setAttribute('aria-expanded', 'false');
    btn.textContent = T.more;
    var panel = document.createElement('div');
    panel.className = 'rl-panel';
    APPS.forEach(function (a) {
      if (a[0] === current) return;
      var link = document.createElement('a');
      link.href = root + a[0] + '/';
      var icon = document.createElement('img');
      icon.src = root + a[3];
      icon.alt = '';
      icon.loading = 'lazy';
      var label = document.createElement('span');
      label.textContent = en ? a[2] : a[1];
      link.appendChild(icon);
      link.appendChild(label);
      panel.appendChild(link);
    });
    var all = document.createElement('a');
    all.className = 'rl-all';
    all.href = root + '#apps';
    all.textContent = T.all + ' →';
    panel.appendChild(all);
    more.appendChild(btn);
    more.appendChild(panel);
    links.appendChild(more);

    function setOpen(open) {
      more.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      setOpen(!more.classList.contains('open'));
    });
    document.addEventListener('click', function (e) {
      if (!more.contains(e.target)) setOpen(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') setOpen(false);
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build);
  else build();
})();
