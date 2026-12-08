import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const dist = join(root, "dist");
const content = JSON.parse(
  await readFile(join(root, "seo-content.json"), "utf8"),
);
const siteOrigin = process.env.PUBLIC_BASE_URL || "https://ozon.fengcv.cn";

const faqs = {
  promo: [
    [
      "免费试用 15 天怎么开始？",
      "联系企微顾问，技术顾问将帮助您开始试用我们的产品。",
    ],
    [
      "已经有 Ozon 店铺，能接入现有业务吗？",
      "可以，联系企微顾问，技术顾问将帮助您实现已有店铺接入。",
    ],
    [
      "为什么说 Ozon管家轻量？",
      "上架、采购、库存和利润在同一个工作台完成。",
    ],
    [
      "可靠性体现在哪里？",
      "更新及时，已稳定运行多月。",
    ],
    [
      "试用结束后怎么续费？",
      "具体后续续费事宜请联系技术支持顾问。",
    ],
  ],
  recruit: [
    [
      "免费试用 15 天如何参与？",
      "可以，联系企微，顾问会根据店铺情况协助开通 15 天试用。",
    ],
    [
      "已经有 Ozon 店铺，适合哪种合作？",
      "可以，联系企微，顾问会根据店铺数据评估适合的工具接入或合作方式。",
    ],
    [
      "没有 Ozon 运营经验，可以开始吗？",
      "可以，联系企微，顾问会提供基础培训和分阶段起步建议。",
    ],
  ],
};

function escapeHtml(value = "") {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function pageUrl(siteKey, slug) {
  return slug === "home"
    ? `${siteOrigin}/${siteKey}/`
    : `${siteOrigin}/${siteKey}/lp/${slug}/`;
}

function navigationFor(siteKey, page) {
  const hiddenTargets = new Set(["#capabilities", "#teams"]);
  if (siteKey === "promo") hiddenTargets.add("#faq");
  if (siteKey === "recruit") hiddenTargets.add("#workflow");
  const items = page.nav.filter((item) => !hiddenTargets.has(item.href));
  if (siteKey === "recruit" && !items.some((item) => item.href === "#comparison")) {
    const faqIndex = items.findIndex((item) => item.href === "#faq");
    items.splice(faqIndex >= 0 ? faqIndex : items.length, 0, {
      label: "招商优势",
      href: "#comparison",
    });
  }
  return items;
}

function staticMarkup(siteKey, page) {
  const contactEmail = process.env.VITE_CONTACT_EMAIL || "3366948@qq.com";
  const contactPhone = process.env.VITE_CONTACT_PHONE || "15265252913";
  const contactHref = process.env.VITE_CONTACT_EMAIL
    ? `mailto:${process.env.VITE_CONTACT_EMAIL}`
    : process.env.VITE_CONTACT_PHONE
      ? `tel:${process.env.VITE_CONTACT_PHONE}`
      : "/privacy/";
  const faqItems = faqs[siteKey]
    .map(
      ([question, answer]) => `
        <article class="faq-item">
          <h3>${escapeHtml(question)}</h3>
          <p>${escapeHtml(answer)}</p>
        </article>`,
    )
    .join("");
  const navItems = navigationFor(siteKey, page)
    .map((item) => `<a href="${escapeHtml(item.href)}">${escapeHtml(item.label)}</a>`)
    .join("");
  const comparison = `
    <section id="comparison" class="comparison-section">
      <div class="container">
        <div class="section-heading section-heading-light">
          <span class="section-kicker">REAL CAPABILITY COMPARISON</span>
          <h2>${siteKey === "recruit" ? "Ozon管家是可交付的优秀闭环" : "Ozon管家高效且优秀"}</h2>
        </div>
        <div class="comparison-table">
        <div class="comparison-row comparison-head"><span>能力维度</span><span>其他运营平台</span><span class="ozon-advantage">Ozon管家优势</span>${siteKey === "promo" ? "<span>定位</span>" : ""}</div>
          <div class="comparison-row"><strong>市场与商品数据</strong><span>全部依赖人工核验，流程繁琐且成本高昂</span><span class="ozon-advantage">流程优化，一定程度减免人工成本</span>${siteKey === "promo" ? "<em>数据判断</em>" : ""}</div>
          <div class="comparison-row"><strong>1688 货源与毛利</strong><span>无法及时根据市场波动自动下架商品</span><span class="ozon-advantage">货源匹配、运费、佣金与毛利核算</span>${siteKey === "promo" ? "<em>利润前置</em>" : ""}</div>
          <div class="comparison-row"><strong>上架与多店商品</strong><span>人工上架，流程繁琐</span><span class="ozon-advantage">支持批量上架管理，快速便捷</span>${siteKey === "promo" ? "<em>规模复制</em>" : ""}</div>
          <div class="comparison-row"><strong>订单与采购履约</strong><span>相关物流经验缺失</span><span class="ozon-advantage">物流经验丰富，链路可靠</span>${siteKey === "promo" ? "<em>交付闭环</em>" : ""}</div>
          <div class="comparison-row"><strong>促销、库存与利润</strong><span>没有最低价保护</span><span class="ozon-advantage">有最低价保护，保证盈利</span>${siteKey === "promo" ? "<em>经营复盘</em>" : ""}</div>
          <div class="comparison-row"><strong>AI 与合规辅助</strong><span>无</span><span class="ozon-advantage">自然语言筛选、违禁扫描与通知翻译</span>${siteKey === "promo" ? "<em>风险辅助</em>" : ""}</div>
        </div>
      </div>
    </section>`;

  return `
    <div class="site-shell" data-ssg="true">
      <header class="site-header">
        <a class="brand" href="#top" aria-label="Ozon管家首页">
          <span>
            <strong>${escapeHtml(page.brand.name)}</strong>
            <small>${escapeHtml(page.brand.english_name)} · ${escapeHtml(page.brand.product)}</small>
          </span>
        </a>
        <nav aria-label="主导航">${navItems}<a class="nav-login" href="#contact">立即咨询</a></nav>
        <div class="header-actions"><span class="header-erp">ERP</span><a class="header-workbench" href="/workbench/">工作台</a><a class="header-cta" href="#contact">免费咨询</a></div>
      </header>
      <main id="top">
        <section class="hero">
          <div class="container hero-content">
            <div class="hero-copy">
              <div class="hero-label"><i></i>${escapeHtml(page.hero.label)}</div>
              <h1>${escapeHtml(page.hero.headline)}<br><span>${escapeHtml(page.hero.highlight)}</span>${
                page.landing.slug === "home"
                  ? `<br><span>实现一个人 OPC 公司</span>`
                  : ""
              }</h1>
              <p class="hero-description">${escapeHtml(page.hero.description)}</p>
              <div class="hero-actions">
                <a class="button button-primary" href="#contact">${escapeHtml(page.hero.primary_cta)} →</a>
                <a class="button button-ghost" href="${siteKey === "recruit" ? "#showcase" : "#workflow"}">${escapeHtml(page.hero.secondary_cta)}</a>
              </div>
            </div>
            <div class="hero-react ssg-hero-summary">
              <span>OZON KEEPER</span>
              <h2>${escapeHtml(page.brand.product)}</h2>
              <p>${escapeHtml(page.brand.tagline)}</p>
            </div>
          </div>
        </section>
        ${
          siteKey === "promo"
            ? `<section id="showcase" class="product-showcase-section">
          <div class="container">
            <div class="section-heading showcase-heading">
              <span class="section-kicker">REAL AI AGENT WORKBENCH</span>
              <h2>高效与智能的选择</h2>
            </div>
            <div class="showcase-grid">
              <article class="showcase-card">
                <div class="showcase-card-head"><span>01 / PRODUCT OPERATIONS</span><strong>多店商品管理</strong></div>
                <figure class="showcase-screen">
                  <div class="showcase-browser-bar"><span class="browser-dots"><i></i><i></i><i></i></span><span>Ozon管家 / Ozon 店铺商品</span><b>LIVE</b></div>
                  <img src="/showcase/ozon-products.jpg" alt="Ozon管家多店商品管理界面，展示 Ozon 店铺商品、SKU、价格、库存和状态" width="1166" height="753" loading="lazy">
                </figure>
                <div class="showcase-card-body">
                  <h3>高效多店联合管理</h3>
                </div>
              </article>
              <article class="showcase-card">
                <div class="showcase-card-head"><span>02 / RISK ALERTS</span><strong>履约预警中心</strong></div>
                <figure class="showcase-screen">
                  <div class="showcase-browser-bar"><span class="browser-dots"><i></i><i></i><i></i></span><span>Ozon管家 / 预警中心</span><b>ALERT</b></div>
                  <img src="/showcase/ozon-alerts.png" alt="Ozon管家履约预警中心界面" width="1164" height="721" loading="lazy">
                </figure>
                <div class="showcase-card-body">
                  <h3>异常订单AI智能预警</h3>
                </div>
              </article>
            </div>
            <div class="showcase-cta">
              <div><strong>Ozon管家高效且强大</strong></div>
              <a class="button button-primary" href="#contact">立刻免费咨询 →</a>
            </div>
          </div>
        </section>`
            : ""
        }
        ${
          siteKey === "recruit"
            ? `<section id="showcase" class="partner-showcase-section">
          <div class="container">
            <div class="section-heading partner-showcase-heading">
              <span class="section-kicker">REAL SYSTEM · SHARED GROWTH</span>
              <h2>Ozon管家具有最优秀的业务能力</h2>
            </div>
            <div class="partner-showcase-list">
              <article class="partner-showcase-card">
                <div class="partner-showcase-title"><span>01</span><div><small>PRODUCT OPERATIONS</small><h3>多店商品，统一管理</h3></div></div>
                <figure class="partner-showcase-frame">
                  <div class="showcase-browser-bar"><span class="browser-dots"><i></i><i></i><i></i></span><span>Ozon管家 / 店铺商品</span><b>LIVE</b></div>
                  <img src="/showcase/ozon-products.jpg" alt="Ozon管家多店商品管理界面" width="1166" height="753" loading="lazy">
                </figure>
              </article>
              <article class="partner-showcase-card">
                <div class="partner-showcase-title"><span>02</span><div><small>RISK OPERATIONS</small><h3>AI预警，避免市场波动造成损失</h3></div></div>
                <figure class="partner-showcase-frame">
                  <div class="showcase-browser-bar"><span class="browser-dots"><i></i><i></i><i></i></span><span>Ozon管家 / 预警中心</span><b>ALERT</b></div>
                  <img src="/showcase/ozon-alerts.png" alt="Ozon管家履约预警中心界面" width="1164" height="721" loading="lazy">
                </figure>
              </article>
            </div>
            <div class="partner-showcase-cta"><div><span class="partner-showcase-offer">加入Ozon管家团队，获取更优质的服务</span></div><a class="button button-primary" href="#contact">立刻加入 →</a></div>
          </div>
        </section>`
            : ""
        }
        ${comparison}
        ${
          siteKey === "recruit"
            ? `<section class="faq-section" id="faq">
          <div class="container">
            <div class="section-heading">
              <span class="section-kicker">${escapeHtml(page.sections.faq.kicker)}</span>
              <h2>${escapeHtml(page.sections.faq.title)}</h2>
              <p>${escapeHtml(page.sections.faq.description)}</p>
            </div>
            <div class="faq-list">${faqItems}</div>
          </div>
        </section>`
            : ""
        }
        <section class="contact-section" id="contact">
          <div class="container">
            <span class="section-kicker">${escapeHtml(page.sections.contact.kicker)}</span>
            <h2>${escapeHtml(page.sections.contact.title)}</h2>
            ${page.sections.contact.description ? `<p>${escapeHtml(page.sections.contact.description)}</p>` : ""}
            <a class="button button-primary" href="${escapeHtml(contactHref)}">联系 Ozon管家</a>
            <p>启用 JavaScript 后可在线提交需求，也可以通过隐私政策中的联系方式与我们沟通。</p>
          </div>
        </section>
      </main>
      <footer class="site-footer">
        <div class="container footer-grid">
          <div><strong>${escapeHtml(page.brand.name)}</strong>${siteKey === "promo" ? "" : `<p>${escapeHtml(page.brand.tagline)}</p>`}</div>
          <div><h3>页面</h3><a href="/${siteKey}/">${siteKey === "promo" ? "Ozon管家推广" : "Ozon管家招商"}</a><a href="/privacy/">隐私政策</a></div>
          <div><h3>联系</h3><a href="tel:${escapeHtml(contactPhone)}">电话：${escapeHtml(contactPhone)}</a><a href="mailto:${escapeHtml(contactEmail)}">邮箱：${escapeHtml(contactEmail)}</a></div>
        </div>
      </footer>
    </div>`;
}

function injectPage(baseHtml, siteKey, slug, page) {
  const url = pageUrl(siteKey, slug);
  const structuredData = {
    "@context": "https://schema.org",
    "@type": "WebPage",
    name: page.landing.title,
    description: page.landing.description,
    url,
    inLanguage: "zh-CN",
    isPartOf: {
      "@type": "WebSite",
      name: "Ozon管家",
      url: siteOrigin,
    },
    about: page.hero.description,
    ...(siteKey === "promo"
      ? {
          mainEntity: {
            "@type": "SoftwareApplication",
            name: "Ozon管家",
            applicationCategory: "BusinessApplication",
            operatingSystem: "Windows 10/11 x64",
            description: page.hero.description,
          },
        }
      : {}),
    ...(siteKey === "recruit" ? { mainEntity: {
      "@type": "FAQPage",
      mainEntity: faqs[siteKey].map(([question, answer]) => ({
        "@type": "Question",
        name: question,
        acceptedAnswer: {
          "@type": "Answer",
          text: answer,
        },
      })),
    }} : {}),
  };
  let html = baseHtml
    .replace(/<title>[\s\S]*?<\/title>/, "<title>Ozon管家</title>")
    .replace(
      /<meta\s+name="description"\s+content="[^"]*"\s*\/?>/,
      `<meta name="description" content="${escapeHtml(page.landing.description)}">`,
    )
    .replace(
      /<div id="app"><\/div>/,
      `<div id="app">${staticMarkup(siteKey, page)}</div>`,
    );

  const headExtras = `
    <meta name="robots" content="index,follow">
    <meta property="og:type" content="website">
    <meta property="og:title" content="${escapeHtml(page.landing.title)}">
    <meta property="og:description" content="${escapeHtml(page.landing.description)}">
    <meta property="og:url" content="${escapeHtml(url)}">
    <link rel="canonical" href="${escapeHtml(url)}">
    <script>window.__INITIAL_SITE__=${JSON.stringify(page).replaceAll("</", "<\\/")};</script>
    <script type="application/ld+json">${JSON.stringify(structuredData).replaceAll("</", "<\\/")}</script>
    <style>
      .ssg-hero-summary { display:grid; align-content:center; gap:12px; padding:36px; border:1px solid rgba(36,107,254,.18); border-radius:24px; color:#10233d; background:rgba(255,255,255,.86); }
      .ssg-hero-summary span { color:#246bfe; font-size:11px; letter-spacing:.16em; }
      .ssg-hero-summary h2 { margin:0; color:#0b1e37; font-size:clamp(24px,4vw,42px); }
      .ssg-hero-summary p { color:#63788f; line-height:1.7; }
    </style>`;
  let rendered = html.replace("</head>", `${headExtras}\n  </head>`);
  const lightThemeLink = rendered.match(
    /<link[^>]+href="[^"]*light-theme-[^"]*\.css"[^>]*>\s*/i,
  );
  if (lightThemeLink) {
    rendered = rendered
      .replace(lightThemeLink[0], "")
      .replace("</head>", `${lightThemeLink[0].trim()}\n  </head>`);
  }
  return rendered;
}

const outputPaths = [];
for (const siteKey of ["promo", "recruit"]) {
  const baseHtml = await readFile(join(dist, siteKey, "index.html"), "utf8");
  for (const [slug, page] of Object.entries(content[siteKey])) {
    const initialPage = {
      ...page,
      nav: navigationFor(siteKey, page),
      hero: {
        ...page.hero,
        ...(siteKey === "recruit"
          ? { secondary_cta: "查看真实工作台" }
          : {}),
      },
      ...(siteKey === "promo"
        ? {
            sections: {
              ...page.sections,
              faq: {
                ...page.sections.faq,
                title: "Ozon管家常见问题",
              },
            },
          }
        : {}),
    };
    const outputPath =
      slug === "home"
        ? join(dist, siteKey, "index.html")
        : join(dist, siteKey, "lp", slug, "index.html");
    await mkdir(dirname(outputPath), { recursive: true });
    await writeFile(
      outputPath,
      injectPage(baseHtml, siteKey, slug, initialPage),
      "utf8",
    );
    outputPaths.push(`/${siteKey}/${slug === "home" ? "" : `lp/${slug}/`}`);
  }
}

const sitemapUrls = [
  ...new Set([
    ...outputPaths.map((path) => `${siteOrigin}${path}`),
    `${siteOrigin}/privacy/`,
  ]),
];
const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${sitemapUrls.map((url) => `  <url>\n    <loc>${url}</loc>\n  </url>`).join("\n")}
</urlset>
`;
await writeFile(join(dist, "sitemap.xml"), sitemap, "utf8");
await writeFile(join(root, "public", "sitemap.xml"), sitemap, "utf8");
await writeFile(
  join(dist, "404.html"),
  `<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="robots" content="noindex,follow">
    <title>Ozon管家</title>
    <style>
      :root{font-family:Inter,"PingFang SC",sans-serif;color:#17352a;background:#f3f6f0}
      *{box-sizing:border-box}body{min-height:100vh;margin:0;display:grid;place-items:center;padding:24px;background:radial-gradient(circle at 80% 10%,#d7f29a,transparent 28rem),#f3f6f0}
      main{width:min(680px,100%);padding:42px;border:1px solid #dae5d7;border-radius:24px;background:#fff;box-shadow:0 24px 70px rgba(23,53,42,.08)}
      span{color:#6b8578;font-size:11px;font-weight:900;letter-spacing:.16em}h1{margin:12px 0;font-size:clamp(38px,8vw,68px)}p{color:#64786f;line-height:1.8}
      div{display:flex;flex-wrap:wrap;gap:12px;margin-top:26px}a{padding:11px 16px;border-radius:9px;color:#f6ffe8;background:#173f2c;text-decoration:none;font-weight:800}a+a{color:#173f2c;background:#eef4e9}
    </style>
  </head>
  <body>
    <main>
      <span>NETWORK ERROR / 404</span>
      <h1>网络问题404</h1>
      <p>页面暂时无法访问，请稍后重试，或返回 Ozon管家推广与招商页面继续浏览。</p>
      <div><a href="/promo/">Ozon管家推广</a><a href="/recruit/">Ozon管家招商</a></div>
    </main>
  </body>
</html>
`,
  "utf8",
);
console.log(`Prerendered ${outputPaths.length} SEO pages`);
