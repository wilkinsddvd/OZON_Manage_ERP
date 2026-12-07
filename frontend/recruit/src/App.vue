<script setup lang="ts">
import { onBeforeUnmount, onMounted, reactive, ref } from "vue";

import {
  firstLeadError,
  normalizeLeadForm,
  validateLeadForm,
  type LeadField,
  type LeadFormErrors,
} from "../../shared/leadValidation";
import ReviewMarquee from "../../shared/ReviewMarquee.vue";
import { FRONTEND_ERROR_MESSAGE } from "../../shared/frontendError";
import { startSectionAutoScroll } from "../../shared/autoSectionScroll";

interface LandingMeta {
  slug: string;
  path: string;
  title: string;
  description: string;
}

interface Capability {
  number: string;
  title: string;
  description: string;
  tag: string;
}

interface Market {
  label: string;
  code: string;
  description: string;
}

interface Stat {
  value: string;
  label: string;
}

interface SectionCopy {
  kicker: string;
  title: string;
  description: string;
}

interface SiteContent {
  landing: LandingMeta;
  brand: { name: string; english_name: string; product: string; tagline: string };
  nav: { label: string; href: string }[];
  hero: {
    label: string;
    headline: string;
    highlight: string;
    description: string;
    primary_cta: string;
    secondary_cta: string;
    proof: Stat[];
  };
  sections: {
    stats: SectionCopy;
    capabilities: SectionCopy;
    workflow: SectionCopy;
    teams: SectionCopy;
    story: SectionCopy;
    faq: SectionCopy;
    contact: SectionCopy;
  };
  form_defaults: {
    market: string;
    team_type: string;
    solution: string;
  };
  platforms: string[];
  stats: Stat[];
  capabilities: Capability[];
  markets: Market[];
  matched_keyword?: string | null;
}

interface Attribution {
  keyword: string;
  bd_vid: string;
  utm_source: string;
  utm_campaign: string;
  utm_term: string;
}

const siteKey = "ozon" as const;
const siteBasePath = "/recruit";

if ("scrollRestoration" in window.history) {
  window.history.scrollRestoration = "manual";
}

const fallbackSite: SiteContent = {
  landing: {
    slug: "home",
    path: "/",
    title: "Ozon管家｜软件轻量化的 Ozon 合作产品，免费试用 15 天",
    description: "Ozon管家以轻量化、可靠的 Ozon 运营软件支撑合作伙伴。免费试用 15 天，好用再续费，帮助店铺成长并赚取更多利润。",
  },
  brand: {
    name: "Ozon管家",
    english_name: "AI Agent",
    product: "Ozon 自动化运营系统与全程合作",
    tagline: "把真实 Ozon 运营工具与全程服务开放给合作伙伴",
  },
  nav: [
    { label: "合作流程", href: "#process" },
    { label: "合作问答", href: "#faq" },
    { label: "申请试用", href: "#contact" },
  ],
  hero: {
    label: "Ozon管家招商 · 共享真实自动化运营能力",
    headline: "AI 自动化电商运营",
    highlight: "把跨境电商变成无人化",
    description: "Ozon管家基于真实 Ozon 桌面系统，把选品、1688 货源、批量上架、多店商品、订单采购、促销库存和利润管理能力开放给合作伙伴，并提供系统接入、运营方法与全程陪跑。",
    primary_cta: "申请招商合作",
    secondary_cta: "查看合作流程",
    proof: [
      { value: "真实系统", label: "八大桌面工作区" },
      { value: "可复制", label: "标准运营流程" },
      { value: "全程服务", label: "接入到持续陪跑" },
    ],
  },
  sections: {
    stats: {
      kicker: "A REAL OZON OPERATIONS SYSTEM",
      title: "合作共享的不是概念，而是一套真实运行的 Ozon 工作台",
      description: "从 Ozon 选品和 1688 货源，到批量上架、多店商品、订单采购、促销库存与利润管理，合作伙伴可以围绕真实产品能力开展业务。",
    },
    capabilities: {
      kicker: "SHARED PRODUCT CAPABILITIES",
      title: "八类真实产品能力，形成可交付的合作伙伴方案",
      description: "系统能力、运营方法和项目服务组合后，可面向 Ozon 卖家、工厂供应链和跨境服务团队复制落地。",
    },
    workflow: {
      kicker: "FROM PRODUCT TO PARTNERSHIP",
      title: "从功能展示、业务诊断，到接入与运营陪跑",
      description: "先确认合作资源和客户场景，再配置产品模块、交付流程与团队分工，最后进入试运营和阶段复盘。",
    },
    teams: {
      kicker: "PARTNER WITH OZON KEEPER",
      title: "寻找能够把产品能力带到真实业务场景的伙伴",
      description: "面向 Ozon 卖家、区域渠道、工厂与 1688 供应链、跨境运营服务商，提供系统和运营能力支持。",
    },
    story: {
      kicker: "SYSTEM PLUS SERVICE",
      title: "产品交付之外，更重要的是把运营流程真正跑通",
      description: "从账号与店铺接入、产品模块配置、团队培训到运营陪跑和阶段复盘，围绕真实业务结果持续优化。",
    },
    faq: {
      kicker: "PARTNER QUESTIONS",
      title: "加入 Ozon管家招商计划前常见的问题",
      description: "告诉我们你的客户资源、供应链、现有业务和团队能力，我们会判断适合的产品合作与交付方式。",
    },
    contact: {
      kicker: "BUILD THE OZON BUSINESS TOGETHER",
      title: "立刻加入",
      description: "",
    },
  },
  form_defaults: {
    market: "俄罗斯",
    team_type: "Ozon 卖家合作",
    solution: "Ozon 选品与店群运营合作",
  },
  platforms: ["Ozon Seller", "1688", "CEL", "OGL", "跨境巴士", "rFBS"],
  stats: [
    { value: "8 类", label: "可交付产品工作区" },
    { value: "多店", label: "Ozon 商品与订单" },
    { value: "1688", label: "货源与利润能力" },
    { value: "全程", label: "接入、培训与陪跑" },
  ],
  capabilities: [
    { number: "01", title: "Ozon 商品与店铺选品", description: "产品支持商品链接、SKU、店铺 ID 和卖家店铺扫描，并按类目、销量、价格与物流规则筛选。", tag: "SELECTION" },
    { number: "02", title: "1688 货源与毛利匹配", description: "匹配 1688 同款货源，结合采购、运费、Ozon 佣金和贴单费核算商品毛利。", tag: "SOURCING" },
    { number: "03", title: "Ozon 批量上架与模板", description: "按 SKU、售价、最低价、重量和尺寸批量上架，支持模板、失败重上和商品图片处理。", tag: "LISTING" },
    { number: "04", title: "Ozon 多店商品与利润", description: "集中查看商品价格、库存、活动、成本和状态，并以统一视图管理多店经营数据。", tag: "PRODUCTS" },
    { number: "05", title: "订单、采购与贴单履约", description: "连接 Ozon 订单、1688 采购、货源信息、贴单、rFBS 运单以及 OGL 物流记录。", tag: "FULFILLMENT" },
    { number: "06", title: "促销、库存与价格保护", description: "管理活动和促销价格范围，批量执行报名、退出、最低价保护和仓库库存修改。", tag: "PROMOTION" },
    { number: "07", title: "利润看板与经营复盘", description: "集中查看收入、成本、订单和店铺余额，帮助合作伙伴建立可复盘的经营分析能力。", tag: "PROFIT" },
    { number: "08", title: "AI 筛选与合规辅助", description: "使用 AI 做商品自然语言筛选、疑似违禁品扫描、采购识别和 Ozon 通知翻译。", tag: "AI ASSIST" },
  ],
  markets: [
    { label: "Ozon 卖家合作", code: "SELLER", description: "用成熟工具和服务提升现有 Ozon 店铺运营能力" },
    { label: "城市与区域伙伴", code: "CITY", description: "连接本地商家、产业带和 Ozon 运营服务需求" },
    { label: "工厂与 1688 供应链", code: "SUPPLY", description: "把产品、货源和成本能力接入 Ozon 选品与采购流程" },
    { label: "跨境运营服务商", code: "SERVICE", description: "用标准工作台承接客户选品、上架、采购和利润服务" },
  ],
};

type SeoWindow = Window & { __INITIAL_SITE__?: SiteContent };
const initialSite = (window as SeoWindow).__INITIAL_SITE__;
const site = ref<SiteContent>(initialSite ?? fallbackSite);
const attribution = captureAttribution();
const menuOpen = ref(false);
const contactOpen = ref(false);
const qrFailed = ref(false);
const heroInView = ref(true);
const showcaseFocused = ref(false);
const activeSection = ref("");
const contactInView = ref(false);
const scrollProgress = ref(0);
const heroSectionRef = ref<HTMLElement | null>(null);
const showcaseRef = ref<HTMLElement | null>(null);
const initialHash = window.location.hash;
let initialAnchorFrame = 0;
let userInteracted = false;
let heroVisibilityObserver: IntersectionObserver | null = null;
let showcaseObserver: IntersectionObserver | null = null;
let navSectionObserver: IntersectionObserver | null = null;
let contactObserver: IntersectionObserver | null = null;
let stopAutoScroll: (() => void) | null = null;

const contactConfig = {
  qrUrl: String(import.meta.env.VITE_WECOM_QR_URL || "/wecom-qr.png").trim(),
  phone: String(import.meta.env.VITE_CONTACT_PHONE || "15265252913").trim(),
  wechatId: String(import.meta.env.VITE_CONTACT_WECHAT_ID || "").trim(),
  email: String(import.meta.env.VITE_CONTACT_EMAIL || "3366948@qq.com").trim(),
  serviceHours: String(import.meta.env.VITE_SERVICE_HOURS || "服务时间以顾问确认为准").trim(),
};
const legalConfig = {
  operatorName: String(
    import.meta.env.VITE_OPERATOR_NAME || "青岛花若印贸易有限公司",
  ).trim(),
  contactEmail: String(
    import.meta.env.VITE_CONTACT_EMAIL || "3366948@qq.com",
  ).trim(),
  icpNumber: String(import.meta.env.VITE_ICP_NUMBER || "").trim(),
};

const form = reactive({
  name: "",
  company: "",
  phone: "",
  email: "",
  market: "俄罗斯",
  teamType: "Ozon 卖家合作",
  solution: "Ozon 选品与店群运营合作",
  message: "",
  consent: false,
});
const submitting = ref(false);
const submitResult = ref("");
const submitError = ref("");
const formErrors = reactive<LeadFormErrors>({});
const touchedFields = reactive<Partial<Record<LeadField, boolean>>>({});

function firstSearchValue(names: string[]): string {
  const params = new URLSearchParams(window.location.search);
  for (const name of names) {
    const value = params.get(name)?.trim();
    if (value) return value;
  }
  return "";
}

function captureAttribution(): Attribution {
  return {
    keyword: firstSearchValue(["kw", "keyword", "bd_keyword", "utm_term"]),
    bd_vid: firstSearchValue(["bd_vid"]),
    utm_source: firstSearchValue(["utm_source"]),
    utm_campaign: firstSearchValue(["utm_campaign"]),
    utm_term: firstSearchValue(["utm_term"]),
  };
}

function publicLandingPath(path: string): string {
  if (!path || path === "/") return `${siteBasePath}/`;
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${siteBasePath}${normalized.replace(/\/+$/, "")}/`;
}

function applyLandingMeta(landing: LandingMeta) {
  document.title = landing.title;
  let description = document.querySelector<HTMLMetaElement>('meta[name="description"]');
  if (!description) {
    description = document.createElement("meta");
    description.name = "description";
    document.head.append(description);
  }
  description.content = landing.description;

  let canonical = document.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  if (!canonical) {
    canonical = document.createElement("link");
    canonical.rel = "canonical";
    document.head.append(canonical);
  }
  canonical.href = new URL(publicLandingPath(landing.path), window.location.origin).toString();
}

function syncFormDefaults(content: SiteContent) {
  const defaults = content.form_defaults;
  if (defaults.market) form.market = defaults.market;
  if (defaults.team_type) form.teamType = defaults.team_type;
  if (defaults.solution) form.solution = defaults.solution;
}

async function loadSite() {
  try {
    const params = new URLSearchParams(window.location.search);
    const pathMatch = window.location.pathname.match(/^\/recruit\/lp\/([^/]+)\/?$/);
    if (pathMatch?.[1]) params.set("landing", decodeURIComponent(pathMatch[1]));

    let query = params.toString();
    query = query ? `${query}&site=${siteKey}` : `site=${siteKey}`;
    const response = await fetch(`/api/site?${query}`);
    if (!response.ok) return;
    const content = (await response.json()) as SiteContent;
    site.value = content;
    syncFormDefaults(content);
    applyLandingMeta(content.landing);

    const landingPath = publicLandingPath(content.landing.path);
    const nextUrl = `${landingPath}${window.location.search}${window.location.hash}`;
    if (`${window.location.pathname}${window.location.search}${window.location.hash}` !== nextUrl) {
      window.history.replaceState(null, "", nextUrl);
    }
  } catch {
    // The landing page remains usable with the embedded content.
  }
}

function toggleMenu() {
  menuOpen.value = !menuOpen.value;
}

function closeMenu() {
  menuOpen.value = false;
}

function openContact() {
  closeMenu();
  contactOpen.value = true;
}

function toggleContact() {
  contactOpen.value = !contactOpen.value;
}

function closeContact() {
  contactOpen.value = false;
}

function markUserInteraction() {
  userInteracted = true;
}

function scrollToAnchor(hash: string, behavior: ScrollBehavior = "smooth") {
  if (!hash || hash === "#") return;
  const id = decodeURIComponent(hash.slice(1));
  const target = document.getElementById(id);
  if (!target) return;

  if (id === "top") {
    window.scrollTo({ top: 0, behavior });
    return;
  }

  const headerHeight = document.querySelector<HTMLElement>(".site-header")?.offsetHeight ?? 76;
  const visibleAnchor =
    target.querySelector<HTMLElement>(
      ".section-heading, .teams-copy, .story-intro, .faq-intro, .contact-copy",
    ) ?? target;
  const anchorGap = 20;
  const top = Math.max(
    0,
    window.scrollY + visibleAnchor.getBoundingClientRect().top - headerHeight - anchorGap,
  );
  window.scrollTo({ top, behavior });
}

function handleAnchorClick(event: MouseEvent) {
  if (
    event.defaultPrevented ||
    event.button !== 0 ||
    event.metaKey ||
    event.ctrlKey ||
    event.shiftKey ||
    event.altKey ||
    !(event.target instanceof Element)
  ) {
    return;
  }

  const anchor = event.target.closest<HTMLAnchorElement>('a[href^="#"]');
  const hash = anchor?.getAttribute("href");
  if (!anchor || !hash || hash === "#" || !document.getElementById(hash.slice(1))) return;

  markUserInteraction();
  event.preventDefault();
  closeMenu();
  closeContact();
  window.history.replaceState(
    null,
    "",
    `${window.location.pathname}${window.location.search}${hash}`,
  );
  scrollToAnchor(hash, "smooth");
}

function handleHashChange() {
  scrollToAnchor(window.location.hash, "smooth");
}

function updateScrollProgress() {
  const root = document.documentElement;
  const scrollable = root.scrollHeight - window.innerHeight;
  scrollProgress.value = scrollable > 0
    ? Math.min(1, Math.max(0, window.scrollY / scrollable))
    : 0;
}

function handleGlobalKeydown(event: KeyboardEvent) {
  markUserInteraction();
  if (event.key === "Escape") closeContact();
}

function alignInitialAnchor() {
  if (!initialHash || userInteracted || window.location.hash !== initialHash) return;
  scrollToAnchor(initialHash, "auto");
}

function scheduleInitialViewportPosition() {
  if (!initialHash) {
    window.scrollTo({ top: 0, behavior: "auto" });
    return;
  }

  initialAnchorFrame = window.requestAnimationFrame(() => {
    initialAnchorFrame = window.requestAnimationFrame(alignInitialAnchor);
  });
}

function validateLeadField(field: LeadField) {
  const errors = validateLeadForm(form);
  formErrors[field] = errors[field];
}

function handleLeadFieldBlur(field: LeadField) {
  touchedFields[field] = true;
  validateLeadField(field);
}

function handleLeadFieldInput(field: LeadField) {
  if (touchedFields[field]) validateLeadField(field);
}

function leadFieldError(field: LeadField): string {
  return touchedFields[field] ? formErrors[field] ?? "" : "";
}

function clearLeadValidation() {
  for (const field of Object.keys(formErrors) as LeadField[]) {
    delete formErrors[field];
  }
  for (const field of Object.keys(touchedFields) as LeadField[]) {
    delete touchedFields[field];
  }
}

function focusLeadField(field: LeadField) {
  requestAnimationFrame(() => {
    const target = document.querySelector<HTMLElement>(
      `[data-lead-field="${field}"]`,
    );
    target?.scrollIntoView({ behavior: "smooth", block: "center" });
    target?.focus({ preventScroll: true });
  });
}

async function submitLead() {
  if (submitting.value) return;
  submitResult.value = "";
  submitError.value = "";
  const errors = validateLeadForm(form);
  clearLeadValidation();
  for (const field of Object.keys(errors) as LeadField[]) {
    formErrors[field] = errors[field];
    touchedFields[field] = true;
  }
  const firstError = firstLeadError(errors);
  if (firstError) {
    submitError.value = "请检查表单中标红的字段后再提交";
    focusLeadField(firstError);
    return;
  }

  const normalized = normalizeLeadForm(form);
  submitting.value = true;
  try {
    const response = await fetch("/api/leads", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        site: siteKey,
        name: normalized.name,
        company: normalized.company,
        phone: normalized.phone,
        email: normalized.email || null,
        market: normalized.market,
        message: `团队类型：${normalized.teamType}\n合作方向：${normalized.solution}\n${normalized.message}`,
        consent: normalized.consent,
        source: `${attribution.keyword || attribution.bd_vid ? "baidu" : "landing"}:${site.value.landing.slug}`,
        landing_page: site.value.landing.path,
        landing_url: window.location.href,
        keyword: attribution.keyword || null,
        bd_vid: attribution.bd_vid || null,
        utm_source: attribution.utm_source || null,
        utm_campaign: attribution.utm_campaign || null,
        utm_term: attribution.utm_term || null,
        referrer: document.referrer || null,
      }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(FRONTEND_ERROR_MESSAGE);
    }
    submitResult.value = body.message;
    form.name = "";
    form.company = "";
    form.phone = "";
    form.email = "";
    form.message = "";
    form.consent = false;
    clearLeadValidation();
  } catch {
    submitError.value = FRONTEND_ERROR_MESSAGE;
  } finally {
    submitting.value = false;
  }
}

let observer: IntersectionObserver | null = null;

onMounted(() => {
  applyLandingMeta(fallbackSite.landing);
  scheduleInitialViewportPosition();
  if (initialHash) {
    void document.fonts?.ready.then(alignInitialAnchor);
  }
  void loadSite().then(() => {
    if (initialHash) window.requestAnimationFrame(alignInitialAnchor);
  });
  window.addEventListener("popstate", loadSite);
  window.addEventListener("keydown", handleGlobalKeydown);
  window.addEventListener("pointerdown", markUserInteraction, { passive: true });
  window.addEventListener("wheel", markUserInteraction, { passive: true });
  window.addEventListener("touchstart", markUserInteraction, { passive: true });
  window.addEventListener("hashchange", handleHashChange);
  window.addEventListener("scroll", updateScrollProgress, { passive: true });
  window.addEventListener("resize", updateScrollProgress);
  document.addEventListener("click", handleAnchorClick);
  updateScrollProgress();
  observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) entry.target.classList.add("is-visible");
      });
    },
    { threshold: 0.12 },
  );
  document.querySelectorAll(".reveal").forEach((element) => observer?.observe(element));
  if (heroSectionRef.value) {
    heroVisibilityObserver = new IntersectionObserver(
      ([entry]) => {
        heroInView.value = Boolean(entry?.isIntersecting);
        if (entry?.isIntersecting) activeSection.value = "";
      },
      { threshold: 0.02 },
    );
    heroVisibilityObserver.observe(heroSectionRef.value);
  }
  if (showcaseRef.value) {
    showcaseObserver = new IntersectionObserver(
      ([entry]) => {
        showcaseFocused.value = Boolean(entry?.isIntersecting);
      },
      { threshold: 0.08 },
    );
    showcaseObserver.observe(showcaseRef.value);
  }
  navSectionObserver = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
      if (visible) activeSection.value = visible.target.id;
    },
    { rootMargin: "-24% 0px -58% 0px", threshold: [0, 0.1, 0.3, 0.6] },
  );
  document.querySelectorAll("main section[id]").forEach((section) => {
    navSectionObserver?.observe(section);
  });
  const contactSection = document.getElementById("contact");
  if (contactSection) {
    contactObserver = new IntersectionObserver(
      ([entry]) => {
        contactInView.value = Boolean(entry?.isIntersecting);
      },
      { threshold: 0.12 },
    );
    contactObserver.observe(contactSection);
  }
  stopAutoScroll = startSectionAutoScroll();
});

onBeforeUnmount(() => {
  stopAutoScroll?.();
  stopAutoScroll = null;
  window.removeEventListener("popstate", loadSite);
  window.removeEventListener("keydown", handleGlobalKeydown);
  window.removeEventListener("pointerdown", markUserInteraction);
  window.removeEventListener("wheel", markUserInteraction);
  window.removeEventListener("touchstart", markUserInteraction);
  window.removeEventListener("hashchange", handleHashChange);
  window.removeEventListener("scroll", updateScrollProgress);
  window.removeEventListener("resize", updateScrollProgress);
  document.removeEventListener("click", handleAnchorClick);
  window.cancelAnimationFrame(initialAnchorFrame);
  observer?.disconnect();
  heroVisibilityObserver?.disconnect();
  showcaseObserver?.disconnect();
  navSectionObserver?.disconnect();
  contactObserver?.disconnect();
});
</script>

<template>
  <div class="site-shell">
    <div
      class="scroll-progress"
      :style="{ transform: `scaleX(${scrollProgress})` }"
      aria-hidden="true"
    />
    <header class="site-header">
      <a class="brand" href="#top" aria-label="Ozon管家首页" @click="closeMenu">
        <span>
          <strong>{{ site.brand.name }}</strong>
          <small>{{ site.brand.english_name }} · {{ site.brand.product }}</small>
        </span>
      </a>

      <nav :class="{ open: menuOpen }" aria-label="主导航">
        <a
          v-for="item in site.nav"
          :key="item.href"
          :href="item.href"
          :class="{ active: activeSection === item.href.slice(1) }"
          :aria-current="activeSection === item.href.slice(1) ? 'page' : undefined"
          @click="closeMenu"
        >
          {{ item.label }}
        </a>
        <a class="nav-login" href="#contact" @click.prevent="openContact">招商合作</a>
      </nav>

      <div class="header-actions">
        <span class="header-erp">ERP</span>
        <a class="header-workbench" href="/workbench/">工作台</a>
        <a class="header-cta" href="#contact" @click.prevent="openContact">申请合作</a>
        <button
          class="menu-toggle"
          type="button"
          :aria-expanded="menuOpen"
          aria-label="打开导航"
          @click="toggleMenu"
        >
          <span />
          <span />
        </button>
      </div>
    </header>

    <main id="top">
      <section ref="heroSectionRef" class="hero">
        <div class="hero-grid" aria-hidden="true" />
        <div class="hero-orb orb-one" aria-hidden="true" />
        <div class="hero-orb orb-two" aria-hidden="true" />

        <div class="container hero-content">
          <div class="hero-copy">
            <div class="hero-label"><i /> {{ site.hero.label }}</div>
            <h1>
              {{ site.hero.headline }}<br />
              <span>{{ site.hero.highlight }}</span>
              <template v-if="site.landing.slug === 'home'">
                <br />
                <span class="hero-opc">实现一个人 OPC 公司</span>
              </template>
            </h1>
            <p class="hero-description">
              {{ site.hero.description }}
            </p>
            <div class="hero-actions">
              <a class="button button-primary" href="#contact" @click.prevent="openContact">{{ site.hero.primary_cta }} <span>→</span></a>
              <a class="button button-ghost" href="#process">{{ site.hero.secondary_cta }}</a>
            </div>
          </div>
          <article class="hero-react hero-wecom-card">
            <div class="hero-wecom-glow" aria-hidden="true" />
            <header class="hero-wecom-head">
              <div>
                <span>企业微信 · 官方顾问</span>
                <h3>扫码添加 Ozon管家顾问</h3>
              </div>
              <b>企微在线</b>
            </header>
            <div class="hero-wecom-qr">
              <img
                v-if="contactConfig.qrUrl && !qrFailed"
                :src="contactConfig.qrUrl"
                alt="Ozon管家企业微信二维码"
                width="878"
                height="840"
                loading="eager"
                decoding="async"
                @error="qrFailed = true"
              />
              <div v-else class="hero-wecom-qr-empty">
                <span>企业微信二维码</span>
                <small>请联系顾问获取最新二维码</small>
              </div>
            </div>
            <p>扫码获取产品功能、招商政策与合作支持</p>
            <div class="hero-wecom-tags">
              <span>招商咨询</span>
              <span>合作评估</span>
              <span>项目支持</span>
            </div>
            <button type="button" class="hero-wecom-button" @click="openContact">
              查看企微联系方式 <span>→</span>
            </button>
          </article>
        </div>

      </section>

      <section class="ogl-highlight-section">
        <div class="container ogl-highlight-layout">
          <div class="ogl-highlight-copy reveal">
            <span class="section-kicker">OGL LOGISTICS</span>
            <h2>
              使用 OGL 物流
              <em>更快、更省地完善履约</em>
            </h2>
            <p>
              把 Ozon 订单、1688 采购、贴单和 OGL 物流记录放进同一流程，帮助合作伙伴更直观地比较履约时效与费用。
            </p>
            <div class="lean-actions">
              <a class="button button-primary" href="#contact" @click.prevent="openContact">
                咨询 OGL 合作支持 <span>→</span>
              </a>
              <a class="lean-text-link" href="#process">查看合作流程</a>
            </div>
          </div>
          <div class="ogl-highlight-points reveal">
            <article>
              <span>01</span>
              <strong>OGL 物流记录</strong>
              <p>订单、采购和物流信息统一进入可追踪的履约流程。</p>
            </article>
            <article>
              <span>02</span>
              <strong>合作交付能力</strong>
              <p>合作伙伴可围绕 OGL 物流与采购履约形成服务方案。</p>
            </article>
            <article>
              <span>03</span>
              <strong>时效费用对比</strong>
              <p>结合真实线路优化履约选择，具体以承运商结算为准。</p>
            </article>
          </div>
        </div>
      </section>

      <section id="process" class="lean-process-section">
        <div class="container">
          <div class="lean-section-heading reveal">
            <span class="section-kicker">PARTNER IN 4 SIMPLE STEPS</span>
            <h2>
              合作不复杂
              <em>4 步开始</em>
            </h2>
          </div>
          <div class="lean-process-grid">
            <a href="#contact" @click.prevent="openContact" class="lean-process-card reveal">
              <b>01</b><strong>联系企微</strong><span>添加顾问并说明业务需求</span>
            </a>
            <a href="#contact" @click.prevent="openContact" class="lean-process-card reveal">
              <b>02</b><strong>免费试用</strong><span>根据店铺情况开通 15 天试用</span>
            </a>
            <a href="#contact" @click.prevent="openContact" class="lean-process-card reveal">
              <b>03</b><strong>具体调整</strong><span>按实际业务调整模块和流程</span>
            </a>
            <a href="#contact" @click.prevent="openContact" class="lean-process-card reveal">
              <b>04</b><strong>持续运营</strong><span>围绕店铺成长和利润持续优化</span>
            </a>
          </div>
        </div>
      </section>

      <section id="faq" class="faq-section">
        <div class="container faq-layout faq-layout-single">
          <div class="faq-list reveal">
            <article class="faq-item">
              <h3>免费试用 15 天如何参与？</h3>
              <p>可以，联系企微，顾问会根据店铺情况协助开通 15 天试用。</p>
            </article>
            <article class="faq-item">
              <h3>已经有 Ozon 店铺，适合哪种合作？</h3>
              <p>可以，联系企微，顾问会根据店铺数据评估适合的工具接入或合作方式。</p>
            </article>
            <article class="faq-item">
              <h3>没有 Ozon 运营经验，可以开始吗？</h3>
              <p>可以，联系企微，顾问会提供基础培训和分阶段起步建议。</p>
            </article>
          </div>
        </div>
      </section>

      <section id="contact" class="contact-section">
        <div class="contact-orb" aria-hidden="true" />
        <div class="container contact-layout">
          <div class="contact-copy reveal">
            <span class="section-kicker light-kicker">START YOUR PARTNER TRIAL</span>
            <h2>申请 15 天免费试用</h2>
            <p>留下店铺、供应链或渠道资源，顾问帮你匹配适合的合作方式。</p>
            <div class="contact-qr-entry">
              <div class="contact-qr-entry-frame">
                <img
                  v-if="contactConfig.qrUrl && !qrFailed"
                  :src="contactConfig.qrUrl"
                  alt="Ozon管家企业微信二维码"
                  width="878"
                  height="840"
                  loading="lazy"
                  decoding="async"
                  @error="qrFailed = true"
                />
                <div v-else class="contact-qr-entry-empty">
                  <strong>企业微信二维码</strong>
                  <span>请联系顾问获取</span>
                </div>
              </div>
              <div class="contact-qr-entry-copy">
                <small>企业微信 · 一对一顾问</small>
                <strong>扫码咨询 15 天免费试用</strong>
                <a href="#wecom-contact-panel" @click.prevent="openContact">
                  打开企微联系方式 <span>→</span>
                </a>
              </div>
            </div>
          </div>

          <form class="lead-form reveal" novalidate @submit.prevent="submitLead">
            <div class="form-heading">
              <span>免费试用与合作申请</span>
              <small>顾问协助开通 15 天试用</small>
            </div>
            <div class="form-row">
              <label :class="{ 'is-invalid': leadFieldError('name') }">
                姓名
                <input
                  v-model.trim="form.name"
                  data-lead-field="name"
                  maxlength="80"
                  autocomplete="name"
                  placeholder="怎么称呼你"
                  :aria-invalid="Boolean(leadFieldError('name'))"
                  @blur="handleLeadFieldBlur('name')"
                  @input="handleLeadFieldInput('name')"
                />
                <small v-if="leadFieldError('name')" class="field-error">{{ leadFieldError("name") }}</small>
              </label>
              <label :class="{ 'is-invalid': leadFieldError('company') }">
                公司
                <input
                  v-model.trim="form.company"
                  data-lead-field="company"
                  maxlength="160"
                  autocomplete="organization"
                  placeholder="公司名称"
                  :aria-invalid="Boolean(leadFieldError('company'))"
                  @blur="handleLeadFieldBlur('company')"
                  @input="handleLeadFieldInput('company')"
                />
                <small v-if="leadFieldError('company')" class="field-error">{{ leadFieldError("company") }}</small>
              </label>
            </div>
            <div class="form-row">
              <label :class="{ 'is-invalid': leadFieldError('phone') }">
                手机或微信
                <input
                  v-model.trim="form.phone"
                  data-lead-field="phone"
                  maxlength="40"
                  autocomplete="tel"
                  inputmode="tel"
                  placeholder="手机号、座机或微信号"
                  :aria-invalid="Boolean(leadFieldError('phone'))"
                  @blur="handleLeadFieldBlur('phone')"
                  @input="handleLeadFieldInput('phone')"
                />
                <small v-if="leadFieldError('phone')" class="field-error">{{ leadFieldError("phone") }}</small>
              </label>
              <label :class="{ 'is-invalid': leadFieldError('email') }">
                邮箱
                <input
                  v-model.trim="form.email"
                  data-lead-field="email"
                  type="email"
                  maxlength="254"
                  autocomplete="email"
                  inputmode="email"
                  placeholder="name@company.com（选填）"
                  :aria-invalid="Boolean(leadFieldError('email'))"
                  @blur="handleLeadFieldBlur('email')"
                  @input="handleLeadFieldInput('email')"
                />
                <small v-if="leadFieldError('email')" class="field-error">{{ leadFieldError("email") }}</small>
              </label>
            </div>
            <label :class="{ 'is-invalid': leadFieldError('market') }">
              主要市场
              <select v-model="form.market" data-lead-field="market" @change="handleLeadFieldBlur('market')">
                <option value="俄罗斯">俄罗斯</option>
                <option value="独联体">独联体</option>
                <option value="俄罗斯与独联体">俄罗斯与独联体</option>
                <option value="其他">其他</option>
              </select>
              <small v-if="leadFieldError('market')" class="field-error">{{ leadFieldError("market") }}</small>
            </label>
            <label :class="{ 'is-invalid': leadFieldError('teamType') }">
              团队类型
              <select v-model="form.teamType" data-lead-field="teamType" @change="handleLeadFieldBlur('teamType')">
                <option v-for="market in site.markets" :key="market.code" :value="market.label">{{ market.label }}</option>
              </select>
              <small v-if="leadFieldError('teamType')" class="field-error">{{ leadFieldError("teamType") }}</small>
            </label>
            <label :class="{ 'is-invalid': leadFieldError('solution') }">
              合作方向
              <select v-model="form.solution" data-lead-field="solution" @change="handleLeadFieldBlur('solution')">
                <option value="Ozon 选品与店群运营合作">Ozon 选品与店群运营合作</option>
                <option value="城市与区域渠道合作">城市与区域渠道合作</option>
                <option value="1688 货源与供应链合作">1688 货源与供应链合作</option>
                <option value="Ozon 订单采购与履约合作">Ozon 订单采购与履约合作</option>
                <option value="跨境运营服务商合作">跨境运营服务商合作</option>
                <option value="全程接入与运营陪跑">全程接入与运营陪跑</option>
              </select>
              <small v-if="leadFieldError('solution')" class="field-error">{{ leadFieldError("solution") }}</small>
            </label>
            <label :class="{ 'is-invalid': leadFieldError('message') }">
              想解决的问题
              <textarea
                v-model.trim="form.message"
                data-lead-field="message"
                maxlength="1200"
                placeholder="例如：所在区域、客户或供应链资源、Ozon 店铺基础、团队能力和希望开展的合作方向……"
                :aria-invalid="Boolean(leadFieldError('message'))"
                @blur="handleLeadFieldBlur('message')"
                @input="handleLeadFieldInput('message')"
              />
              <small v-if="leadFieldError('message')" class="field-error">{{ leadFieldError("message") }}</small>
            </label>
            <label class="consent" :class="{ 'is-invalid': leadFieldError('consent') }">
              <input v-model="form.consent" type="checkbox" required @change="handleLeadFieldBlur('consent')" />
              <span>
                我已阅读并同意
                <a href="/privacy/" target="_blank" rel="noopener">《隐私政策》</a>，
                同意 Ozon管家仅为本次招商合作沟通处理以上信息。
              </span>
            </label>
            <small v-if="leadFieldError('consent')" class="field-error consent-error">{{ leadFieldError("consent") }}</small>
            <button class="button form-submit" type="submit" :disabled="submitting">
              {{ submitting ? "正在提交…" : "提交合作申请" }}
              <span>→</span>
            </button>
            <p v-if="submitResult" class="form-success" role="status">{{ submitResult }}</p>
            <p v-if="submitError" class="form-error" role="alert">{{ submitError }}</p>
          </form>
        </div>
      </section>
    </main>

    <div class="floating-contact" :class="{ 'is-suppressed': !contactOpen && (heroInView || showcaseFocused) }">
      <Transition name="contact-pop">
        <aside
          v-if="contactOpen"
          id="wecom-contact-panel"
          class="wecom-panel"
          role="dialog"
          aria-labelledby="wecom-panel-title"
        >
          <div class="wecom-panel-head">
            <div class="wecom-heading">
              <span class="wecom-mark" aria-hidden="true">
                <svg viewBox="0 0 32 32">
                  <path d="M13.4 6.2c-6.1 0-10.6 4-10.6 9.1 0 2.8 1.5 5.2 4 6.8l-1 3.6 4.1-2.1c1.1.3 2.3.5 3.5.5 6.1 0 10.6-4 10.6-9.1S19.5 6.2 13.4 6.2Z" />
                  <path d="M22.1 13.7c5 0 8.7 3.3 8.7 7.5 0 2.3-1.2 4.3-3.3 5.7l.8 3-3.4-1.7c-.9.2-1.9.4-2.8.4-5 0-8.7-3.3-8.7-7.5s3.7-7.4 8.7-7.4Z" opacity=".64" />
                  <circle cx="9.2" cy="15.1" r="1.35" fill="#ffffff" />
                  <circle cx="17.4" cy="15.1" r="1.35" fill="#ffffff" />
                  <circle cx="19.1" cy="21.1" r="1" fill="#ffffff" />
                  <circle cx="25" cy="21.1" r="1" fill="#ffffff" />
                </svg>
              </span>
              <div>
                <span>企业微信</span>
                <strong id="wecom-panel-title">添加 Ozon管家顾问</strong>
              </div>
            </div>
            <button class="wecom-close" type="button" aria-label="关闭企业微信弹窗" @click="closeContact">
              <span />
              <span />
            </button>
          </div>

          <div class="wecom-body">
            <div class="wecom-qr-frame">
              <img
                v-if="contactConfig.qrUrl && !qrFailed"
                :src="contactConfig.qrUrl"
                alt="Ozon管家企业微信二维码"
                width="878"
                height="840"
                loading="lazy"
                decoding="async"
                @error="qrFailed = true"
              />
              <div v-else class="wecom-qr-empty">
                <span class="qr-corners" aria-hidden="true"><i /><i /><i /><i /></span>
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 4h6v6H4V4Zm10 0h6v6h-6V4ZM4 14h6v6H4v-6Zm10 0h3v3h-3v-3Zm5 3h1v3h-3v-3h2Zm-5 3h3v1h-3v-1Z" />
                </svg>
                <strong>企业微信二维码</strong>
                <small>请联系顾问获取最新二维码</small>
              </div>
            </div>
            <p class="wecom-lead">扫码添加企微顾问，获取 Ozon 自动化运营产品展示、招商合作政策和项目评估建议。</p>

            <div class="wecom-contact-list">
              <div v-if="contactConfig.phone">
                <span>电话咨询</span>
                <a :href="`tel:${contactConfig.phone}`">{{ contactConfig.phone }}</a>
              </div>
              <div v-if="contactConfig.wechatId">
                <span>企业微信号</span>
                <strong>{{ contactConfig.wechatId }}</strong>
              </div>
              <div v-if="contactConfig.email">
                <span>商务邮箱</span>
                <a :href="`mailto:${contactConfig.email}`">{{ contactConfig.email }}</a>
              </div>
              <div v-if="!contactConfig.phone && !contactConfig.wechatId && !contactConfig.email">
                <span>在线咨询</span>
                <strong>提交需求后由顾问联系</strong>
              </div>
              <div>
                <span>服务时间</span>
                <strong>{{ contactConfig.serviceHours }}</strong>
              </div>
            </div>

            <a class="wecom-form-link" href="#contact" @click="closeContact">
              继续填写招商合作申请
              <span>→</span>
            </a>
          </div>
        </aside>
      </Transition>

      <button
        class="floating-contact-trigger"
        type="button"
        aria-label="打开企业微信联系方式"
        aria-haspopup="dialog"
        :aria-expanded="contactOpen"
        aria-controls="wecom-contact-panel"
        @click="toggleContact"
      >
        <span class="floating-contact-icon" aria-hidden="true">
          <svg viewBox="0 0 32 32">
            <path d="M13.4 5.7c-6.4 0-11.1 4.2-11.1 9.6 0 3 1.6 5.6 4.2 7.2l-1 3.9 4.4-2.2c1.1.3 2.3.4 3.5.4 6.4 0 11.1-4.2 11.1-9.5S19.8 5.7 13.4 5.7Z" />
            <path d="M22.3 13.5c5.2 0 9.2 3.4 9.2 7.8 0 2.4-1.3 4.5-3.4 6l.8 3.1-3.6-1.8c-.9.2-1.9.4-3 .4-5.2 0-9.2-3.4-9.2-7.7s4-7.8 9.2-7.8Z" opacity=".56" />
          </svg>
        </span>
        <span class="floating-contact-badge">企微</span>
      </button>
    </div>

    <div
      class="mobile-sticky-cta"
      :class="{ 'is-suppressed': heroInView || showcaseFocused || contactInView }"
    >
      <span>免费试用 15 天，合作赚取更多利润</span>
      <a href="#contact" @click.prevent="openContact">申请试用</a>
    </div>

    <div class="conversion-ribbon" :class="{ 'is-suppressed': heroInView || contactInView }">
      <div class="conversion-ribbon-copy">
        <i />
        <div>
          <strong>免费试用 15 天，好用再续费</strong>
        </div>
      </div>
      <a href="#contact" @click.prevent="openContact">申请试用 <span>→</span></a>
    </div>

    <footer class="site-footer">
      <div class="container footer-grid">
        <div>
          <a class="brand footer-brand" href="#top">
            <span><strong>Ozon管家</strong><small>AI Agent · 招商合作</small></span>
          </a>
          <div class="footer-qr-card">
            <div class="footer-qr-card-frame">
              <img
                v-if="contactConfig.qrUrl && !qrFailed"
                :src="contactConfig.qrUrl"
                alt="Ozon管家企业微信二维码"
                width="112"
                height="112"
                loading="lazy"
                decoding="async"
                @error="qrFailed = true"
              />
              <div v-else class="footer-qr-card-empty">
                <strong>企业微信二维码</strong>
                <small>请联系顾问获取</small>
              </div>
            </div>
            <div class="footer-qr-card-copy">
              <span>企业微信</span>
              <strong>扫码添加企微顾问</strong>
            </div>
          </div>
        </div>
        <div>
          <h3>了解</h3>
          <a href="#process">合作流程</a>
          <a href="#faq">合作问答</a>
          <a href="#contact" @click.prevent="openContact">申请试用</a>
        </div>
        <div>
          <h3>联系</h3>
          <button class="footer-contact-link" type="button" @click="openContact">企业微信咨询</button>
          <a v-if="contactConfig.phone" :href="`tel:${contactConfig.phone}`">电话：{{ contactConfig.phone }}</a>
          <a v-if="contactConfig.email" :href="`mailto:${contactConfig.email}`">邮箱：{{ contactConfig.email }}</a>
          <a href="#contact" @click.prevent="openContact">免费试用 15 天</a>
          <span>服务时间：{{ contactConfig.serviceHours }}</span>
        </div>
        <div>
          <h3>更多</h3>
          <a href="/privacy/">隐私政策</a>
        </div>
      </div>
      <div class="container footer-bottom">
        <span>© 2026 Ozon管家 · 赢在互联</span>
        <span v-if="legalConfig.icpNumber" class="footer-legal">
          {{ legalConfig.operatorName || "运营主体" }} ·
          <a href="https://beian.miit.gov.cn/" target="_blank" rel="noopener">{{ legalConfig.icpNumber }}</a>
        </span>
      </div>
    </footer>
    <ReviewMarquee />
  </div>
</template>
