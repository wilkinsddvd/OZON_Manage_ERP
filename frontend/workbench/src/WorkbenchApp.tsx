import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent, PointerEvent as ReactPointerEvent } from "react";
import { createPortal } from "react-dom";

import { FRONTEND_ERROR_MESSAGE } from "../../shared/frontendError";
import CommissionTool from "./tools/CommissionTool";
import PricingTool from "./tools/PricingTool";
import {
  calculateProfit,
  toNumber,
  type CostModel,
} from "./tools/calculations";

type AuthMode = "login" | "register";
type ModuleKey =
  | "commission"
  | "stores"
  | "shipping"
  | "pricing"
  | "plugins"
  | "ozon"
  | "feedback"
  | "exchange"
  | "profit";
type DeliveryTarget = "pickup" | "door";
type ShippingServiceFilter = "all" | "Express" | "Standard" | "Economy";

const MODULE_TITLES: Record<ModuleKey, string> = {
  commission: "平台佣金",
  stores: "店铺信息",
  shipping: "物流运费",
  pricing: "定价工具",
  plugins: "工具中心",
  ozon: "Ozon快捷入口",
  feedback: "问题反馈",
  exchange: "实时汇率",
  profit: "利润计算器",
};
const AUTH_EMAIL_STORAGE_KEY = "ozon-manager-remembered-email";
const OGL_PRICING_URL =
  "https://help.lotmi-market.com/zh/commissions/marketplace-fees/gls-rates?region=CHN";
const OZON_SELLER_URL =
  "https://seller.ozon.ru/app/registration/signin";
const OZON_MARKET_URL = "https://www.ozon.ru/";

interface WorkbenchUser {
  id: number;
  email: string;
  name: string;
  onboarding_completed: boolean;
  created_at: string;
  last_login_at: string | null;
}

interface WorkbenchModule {
  key: ModuleKey;
  title: string;
  category: string;
  description: string;
  status: "available";
}

interface PluginItem {
  key: string;
  name: string;
  category: string;
  description: string;
  url: string;
  domain: string;
  badge: string;
}

interface Overview {
  user: WorkbenchUser;
  modules: WorkbenchModule[];
  plugins: PluginItem[];
  updated_at: string;
}

interface FeedbackItem {
  id: number;
  text: string;
  category: string;
  enabled: boolean;
  sort_order: number;
}

interface FeedbackPayload {
  items: FeedbackItem[];
  display_count: number;
  playback_seconds: number;
}

interface ExchangeRateResponse {
  base_currency: string;
  quote_currency: string;
  cny_per_rub: number;
  rub_per_cny: number;
  official_date: string;
  source_name: string;
  source_url: string;
  fetched_at: string;
  cached: boolean;
  update_frequency: string;
  notice: string;
}

interface OzonStoreRecord {
  id: number;
  name: string;
  client_id: string;
  status: string;
  product_count: number | null;
  last_synced_at: string | null;
  last_error: string | null;
  created_at: string;
}

interface OzonStoreListResponse {
  items: OzonStoreRecord[];
  total: number;
  query: string;
}

type IssueFeedbackStatus = "new" | "in_progress" | "resolved" | "closed";

interface IssueFeedbackRecord {
  id: number;
  category: string;
  subject: string;
  description: string;
  contact: string | null;
  status: IssueFeedbackStatus;
  admin_notes: string | null;
  created_at: string;
}

interface ShippingQuotePlan {
  quote_id: number | null;
  mode: string;
  service_type: string;
  category_en: string | null;
  category_cn: string | null;
  pickup_price: number | null;
  door_price: number | null;
  pickup_base_price_cny: number | null;
  door_base_price_cny: number | null;
  pickup_price_per_kg_cny: number | null;
  door_price_per_kg_cny: number | null;
  actual_weight_kg: number | null;
  volume_weight_kg: number | null;
  billing_weight_kg: number | null;
  charge_by: string | null;
  billing_rule: string | null;
  billing_formula: string | null;
  transit_time: string | null;
  weight_min_kg: number | null;
  weight_max_kg: number | null;
  goods_value_min_rub: number | null;
  goods_value_max_rub: number | null;
  max_side_cm: number | null;
  max_side_sum_cm: number | null;
  volume_divisor: number | null;
}

interface ShippingCarrierQuote {
  carrier_brand: string;
  plans: ShippingQuotePlan[];
}

interface ShippingQuoteResponse {
  success: boolean;
  carriers: ShippingCarrierQuote[];
  quote_count: number;
  fetched_at: string;
  cached: boolean;
  stale: boolean;
  source_name: string;
  source_url: string;
  notice: string;
  warning: string | null;
}

interface AppliedShipping {
  carrier: string;
  mode: string;
  target: string;
  price: number;
}

class ApiError extends Error {
  code: string;
  requestId: string;
  status: number;
  fields: Array<{ field?: string; message?: string }>;

  constructor(
    message: string,
    options: {
      code?: string;
      requestId?: string;
      status?: number;
      fields?: Array<{ field?: string; message?: string }>;
    } = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.code = options.code ?? "REQUEST_FAILED";
    this.requestId = options.requestId ?? "";
    this.status = options.status ?? 0;
    this.fields = options.fields ?? [];
  }
}

function notifyRequest(delta: number) {
  window.dispatchEvent(
    new CustomEvent("ozon:request-progress", { detail: delta }),
  );
}

function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  notifyRequest(1);
  return fetch(url, {
    credentials: "include",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  })
    .then(async (response) => {
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const error = data.error ?? {};
        throw new ApiError(
          FRONTEND_ERROR_MESSAGE,
          {
            code: error.code || data.error_code,
            requestId:
              error.request_id ||
              data.request_id ||
              response.headers.get("X-Request-ID") ||
              "",
            status: response.status,
            fields: error.fields,
          },
        );
      }
      return data as T;
    })
    .catch((error) => {
      if (error instanceof ApiError) throw error;
      throw new ApiError(FRONTEND_ERROR_MESSAGE, {
        code: "NETWORK_ERROR",
      });
    })
    .finally(() => {
      notifyRequest(-1);
    });
}

function errorMeta(_error: unknown): string {
  return "";
}

function errorMessage(_error: unknown, _fallback: string): string {
  return FRONTEND_ERROR_MESSAGE;
}

function readRequestedModule(): ModuleKey {
  const requested = new URLSearchParams(window.location.search).get("module");
  if (
    requested === "commission" ||
    requested === "stores" ||
    requested === "shipping" ||
    requested === "pricing" ||
    requested === "plugins" ||
    requested === "ozon" ||
    requested === "feedback" ||
    requested === "exchange" ||
    requested === "profit"
  ) {
    return requested;
  }
  return "commission";
}

function readRememberedEmail(): string {
  try {
    return window.localStorage.getItem(AUTH_EMAIL_STORAGE_KEY)?.trim() ?? "";
  } catch {
    return "";
  }
}

function rememberEmail(email: string) {
  try {
    window.localStorage.setItem(
      AUTH_EMAIL_STORAGE_KEY,
      email.trim().toLowerCase(),
    );
  } catch {
    // Login remains available when browser storage is unavailable.
  }
}

function moduleUrl(next: ModuleKey): string {
  return `/workbench/dashboard?module=${next}`;
}

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

function ModuleSkeleton(props: { label: string }) {
  return (
    <div className="module-skeleton" aria-label={`${props.label}加载中`}>
      <div className="module-skeleton-head">
        <i />
        <span />
      </div>
      <div className="module-skeleton-grid">
        <i />
        <i />
        <i />
      </div>
      <strong>{props.label}</strong>
      <small>正在准备数据与计算引擎</small>
    </div>
  );
}

function PageTransition(props: { active: boolean; target: ModuleKey }) {
  return (
    <div
      className={`page-transition${props.active ? " is-active" : ""}`}
      aria-hidden={!props.active}
    >
      <div className="page-transition-grid" />
      <div className="page-transition-core">
        <span className="page-transition-orb">
          <i />
          <i />
          <i />
        </span>
        <small>SWITCHING WORKSPACE</small>
        <strong>{MODULE_TITLES[props.target]}</strong>
        <em>正在同步经营数据</em>
      </div>
    </div>
  );
}

function formatDate(value: string | null): string {
  if (!value) return "首次登录";
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function money(value: number): string {
  return new Intl.NumberFormat("zh-CN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(value) ? value : 0);
}

function serviceName(value: string): string {
  return (
    {
      Express: "空运",
      Standard: "陆空联运",
      Economy: "陆运",
    }[value] ?? value
  );
}

function OzonStoreSearchPanel() {
  const [items, setItems] = useState<OzonStoreRecord[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [connectOpen, setConnectOpen] = useState(false);
  const [storeName, setStoreName] = useState("");
  const [clientId, setClientId] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [connecting, setConnecting] = useState(false);

  async function loadStores(search = query) {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("q", search.trim());
      const suffix = params.toString() ? `?${params.toString()}` : "";
      const data = await requestJson<OzonStoreListResponse>(
        `/api/ozon/stores${suffix}`,
      );
      setItems(data.items);
      if (!data.items.length) setConnectOpen(true);
    } catch (requestError) {
      setError(errorMessage(requestError, "店铺信息获取失败"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadStores("");
  }, []);

  async function connectStore(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setConnecting(true);
    try {
      await requestJson<OzonStoreRecord>("/api/ozon/stores", {
        method: "POST",
        body: JSON.stringify({
          name: storeName.trim(),
          client_id: clientId.trim(),
          api_key: apiKey.trim(),
        }),
      });
      setStoreName("");
      setClientId("");
      setApiKey("");
      setConnectOpen(false);
      await loadStores("");
    } catch (requestError) {
      setError(errorMessage(requestError, "店铺接入失败"));
    } finally {
      setConnecting(false);
    }
  }

  async function refreshStore(store: OzonStoreRecord) {
    setError("");
    try {
      const updated = await requestJson<OzonStoreRecord>(
        `/api/ozon/stores/${store.id}/refresh`,
        { method: "POST" },
      );
      setItems((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      );
    } catch (requestError) {
      setError(errorMessage(requestError, "店铺刷新失败"));
    }
  }

  const productTotal = items.reduce(
    (total, store) => total + (store.product_count ?? 0),
    0,
  );

  return (
    <section className="wb-page store-search-page">
      <header className="tool-hero store-search-hero">
        <div>
          <span>OZON STORE DIRECTORY</span>
          <h1>Ozon店铺信息</h1>
          <p>
            通过 Ozon Seller API 接入自己的店铺，搜索店铺信息并刷新商品数量。Client-Id
            与 Api-Key 仅加密保存在服务端。
          </p>
        </div>
        <div className="tool-hero-metrics">
          <article>
            <strong>{items.length}</strong>
            <span>已接入店铺</span>
          </article>
          <article>
            <strong>{productTotal}</strong>
            <span>商品总数</span>
          </article>
        </div>
      </header>

      <div className="store-search-toolbar">
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void loadStores();
          }}
        >
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="搜索店铺名称或 Client-Id"
            maxLength={160}
          />
          <button type="submit" disabled={loading}>
            {loading ? "搜索中…" : "搜索店铺"}
          </button>
        </form>
        <button
          type="button"
          className="store-connect-toggle"
          onClick={() => setConnectOpen((current) => !current)}
        >
          {connectOpen ? "收起接入表单" : "接入新店铺"}
        </button>
      </div>

      {error && <p className="store-search-error">{error}</p>}

      {connectOpen && (
        <form className="store-connect-card" onSubmit={connectStore}>
          <header>
            <div>
              <span>SELLER API CONNECTION</span>
              <h2>接入 Ozon 店铺</h2>
            </div>
            <small>凭据不会返回前端</small>
          </header>
          <div>
            <label>
              店铺名称
              <input
                value={storeName}
                onChange={(event) => setStoreName(event.target.value)}
                placeholder="例如：俄罗斯主店"
                minLength={2}
                maxLength={160}
                required
              />
            </label>
            <label>
              Client-Id
              <input
                value={clientId}
                onChange={(event) => setClientId(event.target.value)}
                placeholder="Ozon Seller Client-Id"
                maxLength={80}
                autoComplete="off"
                required
              />
            </label>
            <label>
              Api-Key
              <input
                type="password"
                value={apiKey}
                onChange={(event) => setApiKey(event.target.value)}
                placeholder="Ozon Seller Api-Key"
                maxLength={300}
                autoComplete="new-password"
                required
              />
            </label>
          </div>
          <footer>
            <p>
              在 Ozon Seller 后台创建只读或所需权限的 API Key，避免使用无关权限。
            </p>
            <button type="submit" disabled={connecting}>
              {connecting ? "正在验证…" : "验证并接入"}
            </button>
          </footer>
        </form>
      )}

      <div className="store-search-results">
        {items.map((store) => (
          <article className="ozon-store-card" key={store.id}>
            <header>
              <div>
                <span>STORE #{store.id}</span>
                <h2>{store.name}</h2>
              </div>
              <em className={`is-${store.status}`}>
                {store.status === "active" ? "已接入" : "待检查"}
              </em>
            </header>
            <dl>
              <div>
                <dt>Client-Id</dt>
                <dd>{store.client_id}</dd>
              </div>
              <div>
                <dt>商品数量</dt>
                <dd>{store.product_count ?? "—"}</dd>
              </div>
              <div>
                <dt>最近同步</dt>
                <dd>{formatDate(store.last_synced_at)}</dd>
              </div>
            </dl>
            {store.last_error && (
              <p className="ozon-store-card-error">{store.last_error}</p>
            )}
            <footer>
              <span>Ozon Seller API</span>
              <button type="button" onClick={() => void refreshStore(store)}>
                刷新店铺数据
              </button>
            </footer>
          </article>
        ))}
        {!loading && !items.length && (
          <div className="store-search-empty">
            <strong>还没有匹配的店铺</strong>
            <span>接入 Ozon 店铺后，可在这里按店铺名称或 Client-Id 搜索。</span>
          </div>
        )}
        {loading && (
          <div className="store-search-empty">
            <strong>正在读取店铺信息</strong>
            <span>请稍候…</span>
          </div>
        )}
      </div>
    </section>
  );
}

function ExchangeRatePage(props: {
  exchangeRate: ExchangeRateResponse | null;
  exchangeRateBusy: boolean;
  exchangeRateError: string;
  onRefreshRate: () => void;
  onApplyRate: () => void;
}) {
  return (
    <section className="wb-page exchange-rate-page">
      <header className="tool-hero exchange-rate-hero">
        <div>
          <span>LIVE FX · CBR OFFICIAL</span>
          <h1>实时汇率</h1>
          <p>
            查询人民币与卢布官方参考汇率，并可直接应用到 Ozon 利润和定价计算。
          </p>
        </div>
        <button
          type="button"
          disabled={props.exchangeRateBusy}
          onClick={props.onRefreshRate}
        >
          {props.exchangeRateBusy ? "正在刷新…" : "刷新实时汇率"}
        </button>
      </header>

      <section className="exchange-rate-panel">
        <header>
          <div>
            <span>RUB / CNY</span>
            <h2>俄罗斯央行官方汇率</h2>
          </div>
          <p>
            用于人民币售价、卢布尾程费和跨境利润的统一换算。
          </p>
          <button
            type="button"
            disabled={props.exchangeRateBusy}
            onClick={props.onRefreshRate}
          >
            {props.exchangeRateBusy ? "刷新中" : "刷新汇率"}
          </button>
        </header>

        {props.exchangeRate ? (
          <div className="exchange-rate-content">
            <div className="exchange-rate-main">
              <span>1 CNY</span>
              <strong>₽ {money(props.exchangeRate.rub_per_cny)}</strong>
            </div>
            <div className="exchange-rate-secondary">
              <span>1 RUB</span>
              <strong>
                ¥ {props.exchangeRate.cny_per_rub.toFixed(6)}
              </strong>
            </div>
            <div className="exchange-rate-meta">
              <span>
                {props.exchangeRate.cached ? "缓存报价" : "实时报价"}
              </span>
              <strong>
                官方日期 {props.exchangeRate.official_date || "—"}
              </strong>
              <small>
                {props.exchangeRate.source_name} · 获取于{" "}
                {formatDate(props.exchangeRate.fetched_at)}
              </small>
            </div>
            <div className="exchange-rate-actions">
              <button type="button" onClick={props.onApplyRate}>
                应用到利润计算器 →
              </button>
              <a
                href={props.exchangeRate.source_url}
                target="_blank"
                rel="noopener noreferrer"
              >
                查看俄罗斯央行来源 ↗
              </a>
            </div>
            <p>
              {props.exchangeRate.notice} 更新频率：
              {props.exchangeRate.update_frequency}。
            </p>
          </div>
        ) : (
          <div className="exchange-rate-empty">
            {props.exchangeRateError || "正在获取官方汇率…"}
          </div>
        )}
      </section>

      <div className="exchange-rate-usage">
        <article>
          <span>01</span>
          <strong>利润核算</strong>
          <p>统一人民币成本、卢布售价和利润率之间的汇率口径。</p>
        </article>
        <article>
          <span>02</span>
          <strong>尾程费用</strong>
          <p>把卢布尾程费按官方汇率折算为人民币成本。</p>
        </article>
        <article>
          <span>03</span>
          <strong>实时校准</strong>
          <p>支持手动刷新俄罗斯央行数据，失败时显示最近一次缓存。</p>
        </article>
      </div>
    </section>
  );
}

function ProfitReferenceRail() {
  return (
    <aside className="profit-reference-rail">
      <section className="profit-reference-card profit-formula-compact">
        <header>
          <div>
            <span>ONE-SCREEN FORMULA</span>
            <h2>利润计算公式</h2>
          </div>
          <b>利润 ÷ 售价</b>
        </header>
        <p className="profit-formula-symbols">
          <span><b>S</b> 售价 ¥</span>
          <span><b>k</b> 1 CNY = ₽k</span>
        </p>
        <div className="profit-formula-lines">
          <div>
            <span>固定成本</span>
            <code>采购 + 国内 + 跨境</code>
          </div>
          <div>
            <span>比例费用</span>
            <code>S ×（佣金 + 广告 + 其他 + 税）</code>
          </div>
          <div>
            <span>比例尾程</span>
            <code>clamp(S×k×费率, 15, 200) ÷ k</code>
          </div>
          <div>
            <span>固定尾程</span>
            <code>clamp(₽金额, 15, 200) ÷ k</code>
          </div>
          <div>
            <span>总成本</span>
            <code>固定成本 + 比例费用 + 尾程</code>
          </div>
          <div>
            <span>单件利润</span>
            <code>S − 总成本</code>
          </div>
          <div className="is-highlight">
            <span>利润率</span>
            <code>利润 ÷ S</code>
          </div>
        </div>
        <small className="profit-formula-footnote">
          物流费从“物流运费”回填；所有百分比均按人民币售价计算。
        </small>
      </section>
    </aside>
  );
}

export default function WorkbenchApp() {
  const [checking, setChecking] = useState(true);
  const [user, setUser] = useState<WorkbenchUser | null>(null);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [feedback, setFeedback] = useState<FeedbackPayload | null>(null);
  const [exchangeRate, setExchangeRate] =
    useState<ExchangeRateResponse | null>(null);
  const [exchangeRateBusy, setExchangeRateBusy] = useState(false);
  const [exchangeRateError, setExchangeRateError] = useState("");
  const [active, setActive] = useState<ModuleKey>(readRequestedModule);
  const [toolsOpen, setToolsOpen] = useState(
    () => readRequestedModule() === "plugins",
  );
  const [ozonLinksOpen, setOzonLinksOpen] = useState(
    () => readRequestedModule() === "ozon",
  );
  const [transitionTarget, setTransitionTarget] =
    useState<ModuleKey>(readRequestedModule);
  const [transitioning, setTransitioning] = useState(false);
  const [networkBusy, setNetworkBusy] = useState(0);
  const [authMode, setAuthMode] = useState<AuthMode>("login");
  const [email, setEmail] = useState(readRememberedEmail);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [codeSent, setCodeSent] = useState(false);
  const [resendIn, setResendIn] = useState(0);
  const [authError, setAuthError] = useState("");
  const [authErrorMeta, setAuthErrorMeta] = useState("");
  const [authNotice, setAuthNotice] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [authConsent, setAuthConsent] = useState(false);
  const [onboardingOpen, setOnboardingOpen] = useState(false);
  const [onboardingStep, setOnboardingStep] = useState(0);
  const [nicknameDraft, setNicknameDraft] = useState("");
  const [onboardingBusy, setOnboardingBusy] = useState(false);
  const [onboardingError, setOnboardingError] = useState("");
  const [costModel, setCostModel] = useState<CostModel>({
    purchasePrice: "45",
    domesticShipping: "8",
    internationalShipping: "32",
    commissionRate: "15",
    adsRate: "10",
    otherCostRate: "3",
    taxRate: "22",
    rubPerCny: "11.76",
    sellingPrice: "128",
    targetProfitRate: "30",
    strikethroughRate: "30",
    lastMileMode: "rate",
    lastMileRate: "2",
    lastMileFixedRub: "100",
  });
  const [appliedCommission, setAppliedCommission] = useState<string | null>(
    null,
  );
  const [shippingWeightG, setShippingWeightG] = useState("500");
  const [shippingLengthCm, setShippingLengthCm] = useState("20");
  const [shippingWidthCm, setShippingWidthCm] = useState("15");
  const [shippingHeightCm, setShippingHeightCm] = useState("10");
  const [shippingGoodsValue, setShippingGoodsValue] = useState("128");
  const [cnyPerRub, setCnyPerRub] = useState("0.085");
  const [deliveryTarget, setDeliveryTarget] = useState<DeliveryTarget>("pickup");
  const [shippingServiceFilter, setShippingServiceFilter] =
    useState<ShippingServiceFilter>("all");
  const [shippingQuotes, setShippingQuotes] =
    useState<ShippingQuoteResponse | null>(null);
  const [shippingBusy, setShippingBusy] = useState(false);
  const [shippingError, setShippingError] = useState("");
  const [shippingErrorMeta, setShippingErrorMeta] = useState("");
  const [appliedShipping, setAppliedShipping] =
    useState<AppliedShipping | null>(null);

  async function loadOverview() {
    try {
      const data = await requestJson<Overview>("/api/workbench/overview");
      setOverview(data);
    } catch (error) {
      if (
        error instanceof ApiError &&
        (error.code === "AUTH_REQUIRED" ||
          error.code === "AUTH_SESSION_EXPIRED")
      ) {
        setUser(null);
      }
    }
  }

  useEffect(() => {
    requestJson<{ user: WorkbenchUser }>("/api/auth/me")
      .then(({ user: nextUser }) => {
        setUser(nextUser);
        if (window.location.pathname === "/workbench/") {
          window.history.replaceState(null, "", "/workbench/dashboard");
        }
      })
      .catch(() => setUser(null))
      .finally(() => setChecking(false));
  }, []);

  useEffect(() => {
    const handleRequestProgress = (event: Event) => {
      const delta = Number((event as CustomEvent<number>).detail) || 0;
      setNetworkBusy((current) => Math.max(0, current + delta));
    };
    window.addEventListener("ozon:request-progress", handleRequestProgress);
    return () => {
      window.removeEventListener(
        "ozon:request-progress",
        handleRequestProgress,
      );
    };
  }, []);

  useEffect(() => {
    if (user) void loadOverview();
  }, [user?.email]);

  useEffect(() => {
    if (!user) {
      setFeedback(null);
      setExchangeRate(null);
      return;
    }
    requestJson<FeedbackPayload>("/api/workbench/feedback")
      .then(setFeedback)
      .catch(() => setFeedback(null));
    requestJson<ExchangeRateResponse>("/api/workbench/exchange-rate")
      .then(setExchangeRate)
      .catch(() => setExchangeRate(null));
  }, [user?.id]);

  async function loadExchangeRate(refresh = false) {
    setExchangeRateBusy(true);
    setExchangeRateError("");
    try {
      const data = await requestJson<ExchangeRateResponse>(
        `/api/workbench/exchange-rate${refresh ? "?refresh=true" : ""}`,
      );
      setExchangeRate(data);
    } catch (error) {
      setExchangeRateError(errorMessage(error, "实时汇率获取失败"));
    } finally {
      setExchangeRateBusy(false);
    }
  }

  useEffect(() => {
    if (user && !user.onboarding_completed) {
      setNicknameDraft(user.name);
      setOnboardingStep(0);
      setOnboardingError("");
      setOnboardingOpen(true);
    }
  }, [user?.id, user?.onboarding_completed]);

  useEffect(() => {
    if (resendIn <= 0) return;
    const timer = window.setInterval(() => {
      setResendIn((current) => Math.max(0, current - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [resendIn]);

  function commitModule(next: ModuleKey) {
    setActive(next);
    window.history.replaceState(null, "", moduleUrl(next));
  }

  async function switchModule(next: ModuleKey) {
    if (next === active || transitioning) return;
    setTransitionTarget(next);
    if (prefersReducedMotion()) {
      commitModule(next);
      return;
    }

    setTransitioning(true);
    await wait(150);
    commitModule(next);
    await wait(180);
    setTransitioning(false);
  }

  function openPlugin(plugin: PluginItem) {
    void requestJson(`/api/plugins/${plugin.key}/click`, {
      method: "POST",
    }).catch(() => undefined);
  }

  function updateCostModel(patch: Partial<CostModel>) {
    setCostModel((current) => ({ ...current, ...patch }));
  }

  async function queryShippingQuotes() {
    setShippingError("");
    setShippingErrorMeta("");
    const values = {
      package_weight_g: Number(shippingWeightG),
      length_cm: Number(shippingLengthCm),
      width_cm: Number(shippingWidthCm),
      height_cm: Number(shippingHeightCm),
      goods_value_cny: Number(shippingGoodsValue),
      cny_per_rub: Number(cnyPerRub),
      carrier_brand: "OGL",
    };
    if (
      !Number.isFinite(values.package_weight_g) ||
      values.package_weight_g < 1 ||
      values.package_weight_g > 50_000
    ) {
      setShippingError("包裹重量需填写 1 至 50000 克");
      setShippingErrorMeta("FORM_INVALID · package_weight_g");
      return;
    }
    if (
      [values.length_cm, values.width_cm, values.height_cm].some(
        (value) => !Number.isFinite(value) || value <= 0 || value > 250,
      )
    ) {
      setShippingError("长、宽、高需填写 0 至 250 厘米");
      setShippingErrorMeta("FORM_INVALID · dimensions_cm");
      return;
    }
    if (
      !Number.isFinite(values.goods_value_cny) ||
      values.goods_value_cny < 0
    ) {
      setShippingError("货值不能小于 0");
      setShippingErrorMeta("FORM_INVALID · goods_value_cny");
      return;
    }
    if (!Number.isFinite(values.cny_per_rub) || values.cny_per_rub <= 0) {
      setShippingError("人民币兑卢布折算汇率需大于 0");
      setShippingErrorMeta("FORM_INVALID · cny_per_rub");
      return;
    }

    setShippingBusy(true);
    try {
      const result = await requestJson<ShippingQuoteResponse>(
        "/api/workbench/shipping-quotes",
        {
          method: "POST",
          body: JSON.stringify(values),
        },
      );
      setShippingQuotes(result);
      setShippingServiceFilter("all");
    } catch (error) {
      setShippingError(errorMessage(error, "物流报价获取失败"));
      setShippingErrorMeta(errorMeta(error));
    } finally {
      setShippingBusy(false);
    }
  }

  function applyShippingQuote(
    carrier: string,
    plan: ShippingQuotePlan,
    price: number,
  ) {
    const target = deliveryTarget === "pickup" ? "到取货点" : "配送上门";
    updateCostModel({ internationalShipping: price.toFixed(2) });
    setAppliedShipping({
      carrier,
      mode: serviceName(plan.mode),
      target,
      price,
    });
    switchModule("profit");
  }

  function applyCommissionRate(rate: number, category: string) {
    updateCostModel({ commissionRate: rate.toFixed(2) });
    setAppliedCommission(`${category} · ${rate.toFixed(2)}%`);
  }

  function openProfileEditor() {
    if (!user) return;
    setNicknameDraft(user.name);
    setOnboardingStep(0);
    setOnboardingError("");
    setOnboardingOpen(true);
  }

  function continueNicknameStep() {
    const nickname = nicknameDraft.trim();
    if ([...nickname].length < 2 || [...nickname].length > 80) {
      setOnboardingError("昵称需为 2 至 80 个字符");
      return;
    }
    setOnboardingError("");
    setOnboardingStep(1);
  }

  async function completeOnboarding(skipNickname = false) {
    setOnboardingBusy(true);
    setOnboardingError("");
    try {
      const { user: nextUser } = await requestJson<{ user: WorkbenchUser }>(
        "/api/auth/profile",
        {
          method: "PATCH",
          body: JSON.stringify({
            name: skipNickname ? null : nicknameDraft.trim(),
            complete_onboarding: true,
          }),
        },
      );
      setUser(nextUser);
      setOnboardingOpen(false);
      setOnboardingStep(0);
    } catch (error) {
      setOnboardingError(errorMessage(error, "昵称保存失败，请稍后重试"));
    } finally {
      setOnboardingBusy(false);
    }
  }

  const profit = useMemo(() => calculateProfit(costModel), [costModel]);

  const oglCarriers = useMemo(
    () =>
      (shippingQuotes?.carriers ?? []).filter((carrier) =>
        carrier.carrier_brand.toUpperCase().includes("OGL"),
      ),
    [shippingQuotes],
  );

  const shippingPlans = useMemo(() => {
    const plans = oglCarriers.flatMap((carrier) =>
      carrier.plans.map((plan) => ({
        carrier: carrier.carrier_brand,
        plan,
        price:
          deliveryTarget === "pickup" ? plan.pickup_price : plan.door_price,
      })),
    );
    return plans
      .filter(
        (item) =>
          (shippingServiceFilter === "all" ||
            item.plan.mode === shippingServiceFilter) &&
          item.price !== null,
      )
      .sort((left, right) => {
        return (
          Number(left.price) - Number(right.price) ||
          left.carrier.localeCompare(right.carrier, "zh-CN")
        );
      });
  }, [
    deliveryTarget,
    oglCarriers,
    shippingServiceFilter,
  ]);

  async function sendCode() {
    setAuthError("");
    setAuthErrorMeta("");
    setAuthNotice("");
    if (!authConsent) {
      setAuthError("请先阅读并勾选隐私政策");
      setAuthErrorMeta("CONSENT_REQUIRED");
      return;
    }
    if (!email.trim()) {
      setAuthError("请输入邮箱地址");
      setAuthErrorMeta("FORM_INVALID · email");
      return;
    }
    setAuthBusy(true);
    try {
      const result = await requestJson<{
        message: string;
        resend_after: number;
        new_user: boolean;
      }>("/api/auth/email-code", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim(),
          purpose: authMode,
          consent: authConsent,
        }),
      });
      setCodeSent(true);
      setResendIn(result.resend_after);
      setAuthNotice(
        result.new_user
          ? authMode === "register"
            ? "验证码已发送，完成验证后将创建账号"
            : "验证码已发送，首次登录将自动创建账号"
          : result.message,
      );
    } catch (error) {
      setAuthError(errorMessage(error, "验证码发送失败"));
      setAuthErrorMeta(errorMeta(error));
    } finally {
      setAuthBusy(false);
    }
  }

  async function verifyCode(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthError("");
    setAuthErrorMeta("");
    setAuthNotice("");
    if (!authConsent) {
      setAuthError("请先阅读并勾选隐私政策");
      setAuthErrorMeta("CONSENT_REQUIRED");
      return;
    }
    if (authMode === "register" && name.trim().length < 2) {
      setAuthError("请填写至少 2 个字符的昵称");
      setAuthErrorMeta("FORM_INVALID · name");
      return;
    }
    setAuthBusy(true);
    try {
      const { user: nextUser } = await requestJson<{ user: WorkbenchUser }>(
        "/api/auth/email-verify",
        {
          method: "POST",
          body: JSON.stringify({
            email: email.trim(),
            code,
            purpose: authMode,
            name: authMode === "register" ? name.trim() : null,
            consent: authConsent,
          }),
        },
      );
      setUser(nextUser);
      rememberEmail(nextUser.email);
      window.history.replaceState(null, "", "/workbench/dashboard");
    } catch (error) {
      setAuthError(errorMessage(error, "验证失败"));
      setAuthErrorMeta(errorMeta(error));
    } finally {
      setAuthBusy(false);
    }
  }

  async function logout() {
    await requestJson("/api/auth/logout", { method: "DELETE" }).catch(
      () => undefined,
    );
    setUser(null);
    setOverview(null);
    setCode("");
    setCodeSent(false);
    setEmail(readRememberedEmail());
    setAuthMode("login");
    setActive("commission");
    window.history.replaceState(null, "", "/workbench/");
  }

  if (checking) {
    return (
      <div className="wb-loading">
        <span />
        <p>正在验证登录状态</p>
      </div>
    );
  }

  if (!user) {
    return (
      <main className="auth-page">
        <header className="auth-topbar">
          <a className="auth-brand" href="/promo/">
            <span className="auth-brand-mark">O</span>
            <span>
              <strong>Ozon管家</strong>
              <small>AI Agent · Ozon Operations</small>
            </span>
          </a>
          <a className="auth-home-link" href="/promo/">返回首页</a>
        </header>

        <section className="auth-stage">
          <div className="auth-intro">
            <h1>
              <span>AI</span> 放心交给 Ozon管家
            </h1>
            <p>轻量化软件 · 免费试用 15 天 · 好用再续费</p>
          </div>

          <section className="auth-login-card">
            <aside className="auth-side-panel">
              <span className="auth-kicker">OZON KEEPER WORKBENCH</span>
              <h2>{authMode === "login" ? "邮箱登录" : "注册账号"}</h2>
              <p>
                {authMode === "login"
                  ? "登录入口同样支持新邮箱首次验证后自动创建账号。"
                  : "使用邮箱验证码创建独立账号并设置昵称。"}
              </p>
              <ul>
                <li>轻量化软件，登录即可使用</li>
                <li>多店商品、订单和利润集中管理</li>
                <li>免费试用 15 天，好用再续费</li>
              </ul>
              <div className="auth-side-qr">
                <img src="/wecom-qr.png" alt="Ozon管家企业微信二维码" />
                <div>
                  <strong>扫码添加顾问</strong>
                  <span>获取试用与接入支持</span>
                </div>
              </div>
            </aside>

            <div className="auth-form-wrap">
              <div className="auth-form-card">
                <div className="auth-tabs">
                  <button
                    type="button"
                    className={authMode === "login" ? "active" : ""}
                    onClick={() => {
                      setAuthMode("login");
                      setAuthError("");
                      setAuthErrorMeta("");
                      setAuthNotice("");
                      setCode("");
                      setCodeSent(false);
                    }}
                  >
                    邮箱登录
                  </button>
                  <button
                    type="button"
                    className={authMode === "register" ? "active" : ""}
                    onClick={() => {
                      setAuthMode("register");
                      setAuthError("");
                      setAuthErrorMeta("");
                      setAuthNotice("");
                      setCode("");
                      setCodeSent(false);
                    }}
                  >
                    注册账号
                  </button>
                </div>

                <form onSubmit={verifyCode}>
                  <header>
                    <span>{authMode === "login" ? "EMAIL SIGN IN" : "CREATE ACCOUNT"}</span>
                    <h2>{authMode === "login" ? "登录 Ozon管家" : "注册 Ozon管家"}</h2>
                    <p>
                      {authMode === "login"
                        ? "无需密码；新邮箱首次验证成功后也会自动创建账号。"
                        : "填写昵称和邮箱，验证后即可创建新账号。"}
                    </p>
                  </header>

                  {authMode === "register" && (
                    <label>
                      你的昵称
                      <input
                        value={name}
                        onChange={(event) => setName(event.target.value)}
                        placeholder="例如：林先生"
                        autoComplete="name"
                        maxLength={80}
                      />
                    </label>
                  )}
                  <label>
                    邮箱地址
                    <input
                      type="email"
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                      placeholder="name@company.com"
                      autoComplete="email"
                      required
                    />
                  </label>
                  <label>
                    邮箱验证码
                    <div className="code-row">
                      <input
                        value={code}
                        onChange={(event) =>
                          setCode(event.target.value.replace(/\D/g, "").slice(0, 6))
                        }
                        inputMode="numeric"
                        autoComplete="one-time-code"
                        placeholder="6 位验证码"
                        required
                      />
                      <button
                        type="button"
                        className="code-button"
                        onClick={sendCode}
                        disabled={authBusy || resendIn > 0 || !authConsent}
                      >
                        {resendIn > 0
                          ? `${resendIn}s`
                          : codeSent
                            ? "重新获取"
                            : "获取验证码"}
                      </button>
                    </div>
                  </label>
                  {authNotice && <p className="auth-notice">{authNotice}</p>}
                  {authError && (
                    <div className="auth-error" role="alert">
                      <span>{authError}</span>
                      {authErrorMeta && <small>{authErrorMeta}</small>}
                    </div>
                  )}
                  <label className="auth-consent-check">
                    <input
                      type="checkbox"
                      checked={authConsent}
                      onChange={(event) => setAuthConsent(event.target.checked)}
                      required
                    />
                    <span>
                      我已阅读并同意
                      <a href="/privacy/" target="_blank" rel="noopener">
                        《隐私政策》
                      </a>
                      ，同意为登录或注册及账号认证处理邮箱信息。
                    </span>
                  </label>
                  <button
                    className="auth-submit"
                    type="submit"
                    disabled={authBusy || !authConsent}
                  >
                    {authBusy
                      ? "处理中…"
                      : authMode === "login"
                        ? "验证并登录"
                        : "验证并注册"}
                  </button>
                </form>
              </div>
            </div>
          </section>
        </section>

        <footer className="auth-footer">
          <span>© 2026 Ozon管家</span>
          <a href="/privacy/">隐私政策</a>
          <a href="/promo/">Ozon管家推广</a>
          <a href="/recruit/">招商合作</a>
        </footer>
      </main>
    );
  }

  return (
    <div className="wb-shell">
      <div
        className={`network-progress${networkBusy > 0 ? " is-active" : ""}`}
        aria-hidden="true"
      />
      <aside className="wb-sidebar">
        <a className="wb-brand" href="/promo/">
          <strong>Ozon管家</strong>
          <span>WORKBENCH</span>
        </a>
        <nav className="sidebar-primary-nav" aria-label="工作台导航">
          <button
            type="button"
            className={active === "commission" ? "active" : ""}
            onClick={() => switchModule("commission")}
          >
            <i>佣</i>
            <span>平台佣金</span>
          </button>
          <button
            type="button"
            className={active === "exchange" ? "active" : ""}
            onClick={() => switchModule("exchange")}
          >
            <i>汇</i>
            <span>实时汇率</span>
          </button>
          <button
            type="button"
            className={active === "stores" ? "active" : ""}
            onClick={() => switchModule("stores")}
          >
            <i>店</i>
            <span>店铺信息</span>
          </button>
          <button
            type="button"
            className={active === "shipping" ? "active" : ""}
            onClick={() => switchModule("shipping")}
          >
            <i>运</i>
            <span>物流运费</span>
          </button>
          <button
            type="button"
            className={active === "profit" ? "active" : ""}
            onClick={() => switchModule("profit")}
          >
            <i>利</i>
            <span>利润计算器</span>
          </button>
          <button
            type="button"
            className={active === "feedback" ? "active" : ""}
            onClick={() => commitModule("feedback")}
          >
            <i>问</i>
            <span>问题反馈</span>
          </button>
          <details
            className="sidebar-nav-group sidebar-tools-group"
            open={toolsOpen}
            onToggle={(event) => {
              const isOpen = event.currentTarget.open;
              setToolsOpen(isOpen);
              if (isOpen) commitModule("plugins");
            }}
          >
            <summary className={active === "plugins" ? "active" : ""}>
              <i>联</i>
              <span>工具中心</span>
              <small>
                {overview ? overview.plugins.length + 1 : 6}
              </small>
            </summary>
            <div className="sidebar-nav-children">
              {(overview?.plugins ?? []).map((plugin) => (
                <a
                  href={plugin.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => openPlugin(plugin)}
                  key={plugin.key}
                >
                  <i>{plugin.badge}</i>
                  <span>{plugin.name}</span>
                  <em>↗</em>
                </a>
              ))}
              <a
                href={OGL_PRICING_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <i>OGL</i>
                <span>OGL定价</span>
                <em>↗</em>
              </a>
              {!overview && (
                <span className="sidebar-nav-loading">正在加载工具…</span>
              )}
            </div>
          </details>
          <details
            className="sidebar-nav-group sidebar-ozon-links"
            open={ozonLinksOpen}
            onToggle={(event) => {
              const isOpen = event.currentTarget.open;
              setOzonLinksOpen(isOpen);
              if (isOpen) commitModule("ozon");
            }}
          >
            <summary className={active === "ozon" ? "active" : ""}>
              <i>O</i>
              <span>Ozon快捷入口</span>
              <small>官方</small>
            </summary>
            <div className="sidebar-nav-children">
              <a
                href={OZON_SELLER_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <i>售</i>
                <span>快捷登录入口</span>
                <em>↗</em>
              </a>
              <a
                href={OZON_MARKET_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <i>商</i>
                <span>Ozon 商城</span>
                <em>↗</em>
              </a>
            </div>
          </details>
        </nav>
        <div className="sidebar-feedback-stack">
          <FeedbackTicker data={feedback} />
        </div>
        <div className="wb-account">
          <span className="avatar">{user.name.slice(0, 1).toUpperCase()}</span>
          <button
            type="button"
            className="account-identity"
            onClick={openProfileEditor}
            title="编辑昵称"
          >
            <strong>{user.name}</strong>
            <small>{user.email}</small>
          </button>
          <button type="button" onClick={logout}>退出</button>
        </div>
      </aside>

      <main className="wb-main">
        <header className="wb-topbar">
          <div>
            <span>Ozon管家工作台</span>
            <strong>{MODULE_TITLES[active]}</strong>
          </div>
          <div className="wb-topbar-meta">
            <span>最近登录 {formatDate(user.last_login_at)}</span>
            <a href="/promo/">返回官网</a>
          </div>
        </header>

        <div className="wb-view" key={active}>
        {active === "commission" && (
          <CommissionTool
            rubPerCny={toNumber(costModel.rubPerCny)}
            onUseRate={applyCommissionRate}
          />
        )}

        {active === "exchange" && (
          <ExchangeRatePage
            exchangeRate={exchangeRate}
            exchangeRateBusy={exchangeRateBusy}
            exchangeRateError={exchangeRateError}
            onRefreshRate={() => void loadExchangeRate(true)}
            onApplyRate={() => {
              if (!exchangeRate) return;
              updateCostModel({
                rubPerCny: exchangeRate.rub_per_cny.toFixed(4),
              });
              switchModule("profit");
            }}
          />
        )}

        {active === "stores" && <OzonStoreSearchPanel />}

        {active === "shipping" && (
          <section className="wb-page shipping-page">
            <header className="shipping-heading">
              <div>
                <span>OGL LOGISTICS QUOTE</span>
                <h1>OGL 物流运费</h1>
                <p>
                  输入包裹实重与尺寸，只统计 OGL 的计费重量、运费和参考时效。
                </p>
              </div>
              <a
                className="shipping-source-link"
                href={
                  shippingQuotes?.source_url ??
                  "https://ozon.bcserp.com/knowledge/logisticsQuote"
                }
                target="_blank"
                rel="noopener noreferrer"
              >
                打开 OGL 官方报价页 ↗
              </a>
            </header>

            <div className="shipping-workspace">
              <aside className="shipping-form-panel">
                <header>
                  <span>01 / 包裹信息</span>
                  <h2>计算 OGL 运费</h2>
                  <p>档位来自公开报价接口，价格按 OGL 六档费率本地复核。</p>
                </header>

                <div className="shipping-input-grid">
                  <UnitField
                    label="包裹实重"
                    unit="g"
                    value={shippingWeightG}
                    onChange={setShippingWeightG}
                    min="1"
                    max="50000"
                    step="1"
                  />
                  <UnitField
                    label="货值"
                    unit="CNY"
                    value={shippingGoodsValue}
                    onChange={setShippingGoodsValue}
                    min="0"
                    step="0.01"
                  />
                </div>

                <div className="shipping-dimensions">
                  <span>包裹尺寸</span>
                  <div className="shipping-input-grid shipping-dimension-grid">
                    <UnitField
                      label="长"
                      unit="cm"
                      value={shippingLengthCm}
                      onChange={setShippingLengthCm}
                      min="0.1"
                      max="250"
                      step="0.1"
                    />
                    <UnitField
                      label="宽"
                      unit="cm"
                      value={shippingWidthCm}
                      onChange={setShippingWidthCm}
                      min="0.1"
                      max="250"
                      step="0.1"
                    />
                    <UnitField
                      label="高"
                      unit="cm"
                      value={shippingHeightCm}
                      onChange={setShippingHeightCm}
                      min="0.1"
                      max="250"
                      step="0.1"
                    />
                  </div>
                </div>

                <UnitField
                  label="汇率（1 RUB）"
                  unit="CNY"
                  value={cnyPerRub}
                  onChange={setCnyPerRub}
                  min="0.000001"
                  step="0.000001"
                />

                <div className="shipping-delivery">
                  <span>末端配送</span>
                  <div className="shipping-segmented">
                    <button
                      type="button"
                      className={deliveryTarget === "pickup" ? "active" : ""}
                      onClick={() => setDeliveryTarget("pickup")}
                    >
                      到取货点
                    </button>
                    <button
                      type="button"
                      className={deliveryTarget === "door" ? "active" : ""}
                      onClick={() => setDeliveryTarget("door")}
                    >
                      配送上门
                    </button>
                  </div>
                </div>

                <button
                  className="shipping-query-button"
                  type="button"
                  onClick={queryShippingQuotes}
                  disabled={shippingBusy}
                >
                  {shippingBusy ? "正在计算运费…" : "查询物流运费"}
                </button>
                <small className="shipping-form-note">
                  OGL 小件按实重计费；大件按实重与体积重取大。最终费用以实际结算为准。
                </small>
              </aside>

              <section className="shipping-results-panel">
                {!shippingQuotes && !shippingBusy && (
                  <div className="shipping-empty">
                    <span>SHIPPING ROUTE</span>
                    <h2>让运费进入利润核算</h2>
                    <p>
                      完成左侧包裹信息后查询，即可对比全部可用渠道，并将选中运费直接回填到利润计算器。
                    </p>
                    <div>
                      <i>OGL</i>
                      <span>专项运费报价</span>
                    </div>
                  </div>
                )}

                {shippingBusy && (
                  <div className="shipping-loading">
                    <i />
                    <strong>正在获取实时物流报价</strong>
                    <span>比对承运商、计费重量与配送时效…</span>
                  </div>
                )}

                {shippingError && (
                  <div className="shipping-error" role="alert">
                    <strong>报价获取失败</strong>
                    <span>{shippingError}</span>
                    {shippingErrorMeta && (
                      <small className="error-code">{shippingErrorMeta}</small>
                    )}
                    <a
                      href="https://ozon.bcserp.com/knowledge/logisticsQuote"
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      前往卖家国度查询 ↗
                    </a>
                  </div>
                )}

                {shippingQuotes && !shippingBusy && (
                  <>
                    <div className="shipping-summary">
                      <article>
                        <span>可用渠道</span>
                        <strong>{shippingPlans.length}</strong>
                        <small>条 OGL 报价</small>
                      </article>
                      <article>
                        <span>承运商</span>
                        <strong>OGL</strong>
                        <small>{oglCarriers.length > 0 ? "已匹配" : "未返回"}</small>
                      </article>
                      <article>
                        <span>当前最低价</span>
                        <strong>
                          {shippingPlans[0]
                            ? `¥ ${money(Number(shippingPlans[0].price))}`
                            : "--"}
                        </strong>
                        <small>
                          {shippingPlans[0]
                            ? `${shippingPlans[0].carrier} · ${serviceName(shippingPlans[0].plan.mode)}`
                            : "暂无匹配"}
                        </small>
                      </article>
                    </div>

                    {shippingQuotes.warning && (
                      <p className="shipping-warning">
                        {shippingQuotes.warning}
                      </p>
                    )}

                    <div className="shipping-result-toolbar">
                      <div className="shipping-carrier-lock">
                        <span>承运商</span>
                        <strong>OGL</strong>
                      </div>
                      <div className="shipping-service-filter">
                        {(
                          [
                            ["all", "全部"],
                            ["Express", "空运"],
                            ["Standard", "陆空"],
                            ["Economy", "陆运"],
                          ] as const
                        ).map(([value, label]) => (
                          <button
                            type="button"
                            className={
                              shippingServiceFilter === value ? "active" : ""
                            }
                            key={value}
                            onClick={() => setShippingServiceFilter(value)}
                          >
                            {label}
                          </button>
                        ))}
                      </div>
                      <span>
                        {shippingPlans.length} 条 · 更新于{" "}
                        {formatDate(shippingQuotes.fetched_at)}
                        {shippingQuotes.cached ? " · 缓存" : ""}
                      </span>
                    </div>

                    {shippingPlans.length > 0 ? (
                      <div className="shipping-plan-grid">
                        {shippingPlans.map(({ carrier, plan, price }, index) => {
                          const basePrice =
                            deliveryTarget === "pickup"
                              ? plan.pickup_base_price_cny
                              : plan.door_base_price_cny;
                          const pricePerKg =
                            deliveryTarget === "pickup"
                              ? plan.pickup_price_per_kg_cny
                              : plan.door_price_per_kg_cny;
                          return (
                            <article
                              className={`shipping-plan-card${index === 0 ? " is-best" : ""}`}
                              key={`${carrier}-${plan.quote_id ?? index}-${plan.mode}-${plan.transit_time}`}
                            >
                              <header>
                                <div>
                                  <span>{carrier}</span>
                                  <h3>{serviceName(plan.mode)}</h3>
                                </div>
                                <em>
                                  {index === 0
                                    ? "当前最低"
                                    : plan.service_type}
                                </em>
                              </header>
                              <div className="shipping-plan-price">
                                <strong>¥ {money(Number(price))}</strong>
                                <span>
                                  {deliveryTarget === "pickup"
                                    ? "到取货点"
                                    : "配送上门"}
                                </span>
                              </div>
                              <dl>
                                <div>
                                  <dt>参考时效</dt>
                                  <dd>{plan.transit_time || "--"} 天</dd>
                                </div>
                                <div>
                                  <dt>计费方式</dt>
                                  <dd>{plan.charge_by || "--"}</dd>
                                </div>
                                <div>
                                  <dt>实重</dt>
                                  <dd>
                                    {plan.actual_weight_kg === null
                                      ? "--"
                                      : `${plan.actual_weight_kg.toFixed(2)} kg`}
                                  </dd>
                                </div>
                                {plan.volume_weight_kg !== null && (
                                  <div>
                                    <dt>体积重</dt>
                                    <dd>{plan.volume_weight_kg.toFixed(2)} kg</dd>
                                  </div>
                                )}
                                {plan.billing_weight_kg !== null && (
                                  <div>
                                    <dt>计费重量</dt>
                                    <dd>{plan.billing_weight_kg.toFixed(2)} kg</dd>
                                  </div>
                                )}
                                {basePrice !== null && pricePerKg !== null && (
                                  <div>
                                    <dt>基础价 + 公斤价</dt>
                                    <dd>
                                      ¥ {money(basePrice)} + ¥{" "}
                                      {money(pricePerKg)}/kg
                                    </dd>
                                  </div>
                                )}
                                {plan.billing_rule && (
                                  <div>
                                    <dt>计费规则</dt>
                                    <dd>{plan.billing_rule}</dd>
                                  </div>
                                )}
                              </dl>
                              {plan.billing_formula && (
                                <p className="shipping-formula">
                                  {plan.billing_formula}
                                </p>
                              )}
                              {(plan.weight_min_kg !== null ||
                                plan.goods_value_min_rub !== null ||
                                plan.max_side_cm !== null) && (
                                <div className="shipping-rate-limits">
                                  {plan.weight_min_kg !== null &&
                                    plan.weight_max_kg !== null && (
                                      <span>
                                        重量 {plan.weight_min_kg}–
                                        {plan.weight_max_kg} kg
                                      </span>
                                    )}
                                  {plan.goods_value_min_rub !== null &&
                                    plan.goods_value_max_rub !== null && (
                                      <span>
                                        商品售价 ₽
                                        {plan.goods_value_min_rub}–
                                        {plan.goods_value_max_rub}
                                      </span>
                                    )}
                                  {plan.max_side_cm !== null && (
                                    <span>
                                      单边 ≤ {plan.max_side_cm} cm
                                    </span>
                                  )}
                                  {plan.max_side_sum_cm !== null && (
                                    <span>
                                      三边和 ≤ {plan.max_side_sum_cm} cm
                                    </span>
                                  )}
                                </div>
                              )}
                              <footer>
                                <span>
                                  {[plan.category_cn, plan.category_en]
                                    .filter(Boolean)
                                    .join(" · ") || "标准包裹"}
                                </span>
                                <button
                                  type="button"
                                  onClick={() =>
                                    applyShippingQuote(
                                      carrier,
                                      plan,
                                      Number(price),
                                    )
                                  }
                                >
                                  填入利润计算器
                                </button>
                              </footer>
                            </article>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="shipping-no-match">
                        官方接口当前没有返回符合条件的 OGL 报价，请调整包裹参数或运输方式。
                      </div>
                    )}

                    <p className="shipping-disclaimer">
                      {shippingQuotes.notice} 来源：
                      <a
                        href={shippingQuotes.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        {shippingQuotes.source_name}
                      </a>
                    </p>
                  </>
                )}
              </section>
            </div>
          </section>
        )}

        {active === "pricing" && (
          <PricingTool
            model={costModel}
            onChange={updateCostModel}
            onOpenShipping={() => switchModule("shipping")}
            onApply={(price) => {
              updateCostModel({ sellingPrice: price.toFixed(2) });
              switchModule("profit");
            }}
          />
        )}

        {active === "profit" && (
          <section className="wb-page profit-page">
            <header className="tool-hero profit-hero">
              <div>
                <span>PROFIT CALCULATOR</span>
                <h1>OZON 跨境利润计算器</h1>
                <p>
                  汇总采购、国内费用、跨境物流、平台佣金、广告、税费和尾程费，计算单件利润与真实成本回报。
                </p>
              </div>
              <button type="button" onClick={() => switchModule("pricing")}>
                反推建议售价
              </button>
            </header>
            {appliedCommission && (
              <div className="shipping-applied commission-applied">
                <div>
                  <span>平台佣金已回填</span>
                  <strong>{appliedCommission}</strong>
                </div>
                <button
                  type="button"
                  onClick={() => switchModule("commission")}
                >
                  重新选择类目
                </button>
              </div>
            )}
            {appliedShipping && (
              <div className="shipping-applied">
                <div>
                  <span>物流报价已回填</span>
                  <strong>
                    {appliedShipping.carrier} · {appliedShipping.mode} ·{" "}
                    {appliedShipping.target} ¥{" "}
                    {money(appliedShipping.price)}
                  </strong>
                </div>
                <button type="button" onClick={() => switchModule("shipping")}>
                  调整渠道
                </button>
              </div>
            )}
            <div className="profit-workbench-grid">
              <ProfitReferenceRail />
              <div className="profit-calculator-column">
                <div className="profit-layout advanced-profit-layout">
                  <div className="profit-form advanced-profit-form">
                <NumberField
                  label="采购成本（CNY）"
                  value={costModel.purchasePrice}
                  onChange={(value) =>
                    updateCostModel({ purchasePrice: value })
                  }
                />
                <NumberField
                  label="国内运费 + 贴单（CNY）"
                  value={costModel.domesticShipping}
                  onChange={(value) =>
                    updateCostModel({ domesticShipping: value })
                  }
                />
                <NumberField
                  label="跨境物流（CNY）"
                  value={costModel.internationalShipping}
                  onChange={(value) =>
                    updateCostModel({ internationalShipping: value })
                  }
                />
                <NumberField
                  label="平台佣金（%）"
                  value={costModel.commissionRate}
                  onChange={(value) =>
                    updateCostModel({ commissionRate: value })
                  }
                />
                <NumberField
                  label="广告费率（%）"
                  value={costModel.adsRate}
                  onChange={(value) => updateCostModel({ adsRate: value })}
                />
                <NumberField
                  label="其他费率（%）"
                  value={costModel.otherCostRate}
                  onChange={(value) =>
                    updateCostModel({ otherCostRate: value })
                  }
                />
                <NumberField
                  label="增值税率（%）"
                  value={costModel.taxRate}
                  onChange={(value) => updateCostModel({ taxRate: value })}
                />
                <NumberField
                  label="汇率（1 CNY = ? RUB）"
                  value={costModel.rubPerCny}
                  onChange={(value) => updateCostModel({ rubPerCny: value })}
                  step="0.0001"
                />
                <NumberField
                  label="商品售价（CNY）"
                  value={costModel.sellingPrice}
                  onChange={(value) =>
                    updateCostModel({ sellingPrice: value })
                  }
                />
                <div className="profit-last-mile">
                  <span>尾程费</span>
                  <div className="tool-mode-switch">
                    <button
                      type="button"
                      className={
                        costModel.lastMileMode === "rate" ? "active" : ""
                      }
                      onClick={() =>
                        updateCostModel({ lastMileMode: "rate" })
                      }
                    >
                      按比例
                    </button>
                    <button
                      type="button"
                      className={
                        costModel.lastMileMode === "fixed" ? "active" : ""
                      }
                      onClick={() =>
                        updateCostModel({ lastMileMode: "fixed" })
                      }
                    >
                      固定值
                    </button>
                  </div>
                  {costModel.lastMileMode === "rate" ? (
                    <NumberField
                      label="尾程费比例（%）"
                      value={costModel.lastMileRate}
                      onChange={(value) =>
                        updateCostModel({ lastMileRate: value })
                      }
                    />
                  ) : (
                    <NumberField
                      label="固定尾程费（RUB）"
                      value={costModel.lastMileFixedRub}
                      onChange={(value) =>
                        updateCostModel({ lastMileFixedRub: value })
                      }
                    />
                  )}
                </div>
                  </div>
                  <div className="profit-result advanced-profit-result">
                <span>预估单件利润</span>
                <strong className={profit.profit >= 0 ? "positive" : "negative"}>
                  ¥ {money(profit.profit)}
                </strong>
                <div className="profit-result-pair">
                  <span>成本利润率</span>
                  <b>{money(profit.costProfitRate)}%</b>
                </div>
                <div className="profit-result-pair">
                  <span>售价利润率</span>
                  <b>{money(profit.salesMargin)}%</b>
                </div>
                <div className="profit-result-pair">
                  <span>实际售价</span>
                  <b>₽ {money(profit.salePriceRub)}</b>
                </div>
                <div className="profit-cost-breakdown">
                  <div><span>采购 + 国内 + 跨境</span><b>¥ {money(profit.fixedCost)}</b></div>
                  <div><span>平台佣金</span><b>¥ {money(profit.commission)}</b></div>
                  <div><span>广告费</span><b>¥ {money(profit.ads)}</b></div>
                  <div><span>其他费用</span><b>¥ {money(profit.other)}</b></div>
                  <div><span>税费</span><b>¥ {money(profit.tax)}</b></div>
                  <div><span>尾程费</span><b>¥ {money(profit.lastMile)}</b></div>
                  <div className="is-total"><span>总成本</span><b>¥ {money(profit.totalCost)}</b></div>
                </div>
                  </div>
                </div>
                <p className="workbench-note">
                  利润公式与定价工具统一：总成本包含尾程费、佣金、广告、其他费率和税费；跨境物流可直接从“物流运费”回填。
                </p>
              </div>
            </div>
          </section>
        )}

        {active === "feedback" && (
          <section className="wb-page feedback-page">
            <header className="page-heading">
              <span>ISSUE FEEDBACK</span>
              <h1>问题反馈</h1>
              <p>描述遇到的问题，或扫码添加企微顾问。运营后台会统一跟踪处理状态。</p>
            </header>
            <IssueFeedbackPanel userEmail={user.email} />
          </section>
        )}

        {active === "plugins" && (
          <section className="wb-page">
            <header className="page-heading">
              <span>TOOL DIRECTORY</span>
              <h1>工具中心</h1>
              <p>所有工具均通过第三方官方站点打开，账号、服务与计费由对应供应商提供。</p>
            </header>

            <div className="plugin-grid">
              {(overview?.plugins ?? []).map((plugin) => (
                <a
                  className="plugin-card"
                  href={plugin.url}
                  key={plugin.key}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => openPlugin(plugin)}
                >
                  <div className="plugin-card-head">
                    <i>{plugin.badge}</i>
                    <span>{plugin.category}</span>
                  </div>
                  <h2>{plugin.name}</h2>
                  <p>{plugin.description}</p>
                  <footer>
                    <span>{plugin.domain}</span>
                    <strong>前往官网 ↗</strong>
                  </footer>
                </a>
              ))}
              <a
                className="plugin-card"
                href={OGL_PRICING_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <div className="plugin-card-head">
                  <i>OGL</i>
                  <span>物流定价</span>
                </div>
                <h2>OGL定价</h2>
                <p>查看 OGL / GLS 市场费用与区域费率说明。</p>
                <footer>
                  <span>help.lotmi-market.com</span>
                  <strong>前往官网 ↗</strong>
                </footer>
              </a>
            </div>
            {!overview && (
              <ModuleSkeleton label="正在同步插件目录" />
            )}
          </section>
        )}
        {active === "ozon" && (
          <section className="wb-page">
            <header className="page-heading">
              <span>OZON OFFICIAL LINKS</span>
              <h1>Ozon快捷入口</h1>
              <p>快速进入 Ozon 卖家后台与 Ozon 商城，账号登录由 Ozon 官方站点处理。</p>
            </header>

            <div className="plugin-grid">
              <a
                className="plugin-card"
                href={OZON_SELLER_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <div className="plugin-card-head">
                  <i>售</i>
                  <span>卖家后台</span>
                </div>
                <h2>快捷登录入口</h2>
                <p>进入 Ozon Seller 官方后台，管理店铺、商品和订单。</p>
                <footer>
                  <span>seller.ozon.ru</span>
                  <strong>前往官网 ↗</strong>
                </footer>
              </a>
              <a
                className="plugin-card"
                href={OZON_MARKET_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <div className="plugin-card-head">
                  <i>商</i>
                  <span>买家商城</span>
                </div>
                <h2>Ozon 商城</h2>
                <p>访问 Ozon 官方商城，查看商品、类目、活动和市场信息。</p>
                <footer>
                  <span>ozon.ru</span>
                  <strong>前往官网 ↗</strong>
                </footer>
              </a>
            </div>
          </section>
        )}
        </div>
      </main>
      <PageTransition
        active={transitioning}
        target={transitionTarget}
      />
      <WorkbenchWecomDock />
      <OnboardingModal
        open={onboardingOpen}
        step={onboardingStep}
        nickname={nicknameDraft}
        email={user.email}
        busy={onboardingBusy}
        error={onboardingError}
        onNicknameChange={setNicknameDraft}
        onNext={continueNicknameStep}
        onBack={() => setOnboardingStep((step) => Math.max(0, step - 1))}
        onContinueGuide={() => setOnboardingStep(2)}
        onComplete={() => completeOnboarding(false)}
        onSkip={() => completeOnboarding(true)}
      />
    </div>
  );
}

function OnboardingModal(props: {
  open: boolean;
  step: number;
  nickname: string;
  email: string;
  busy: boolean;
  error: string;
  onNicknameChange: (value: string) => void;
  onNext: () => void;
  onBack: () => void;
  onContinueGuide: () => void;
  onComplete: () => void;
  onSkip: () => void;
}) {
  if (!props.open) return null;
  const nicknameLength = [...props.nickname.trim()].length;

  return (
    <div className="onboarding-overlay">
      <section
        className="onboarding-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="onboarding-title"
        aria-describedby="onboarding-description"
      >
        <div className="onboarding-progress" aria-label={`第 ${props.step + 1} 步，共 3 步`}>
          {[0, 1, 2].map((step) => (
            <i
              className={step <= props.step ? "is-active" : ""}
              key={step}
            />
          ))}
        </div>

        {props.step === 0 && (
          <>
            <header className="onboarding-head">
              <span>01 / PROFILE</span>
              <h2 id="onboarding-title">先给自己取个昵称</h2>
              <p id="onboarding-description">
                这个昵称会显示在工作台和后续协作记录中，你可以随时点击账户昵称重新编辑。
              </p>
            </header>
            <div className="onboarding-profile">
              <div className="onboarding-avatar">
                {props.nickname.trim().slice(0, 1).toUpperCase() || "O"}
              </div>
              <label>
                你的昵称
                <input
                  autoFocus
                  maxLength={80}
                  value={props.nickname}
                  onChange={(event) =>
                    props.onNicknameChange(event.target.value)
                  }
                  onKeyDown={(event) => {
                    if (event.key === "Enter") {
                      event.preventDefault();
                      props.onNext();
                    }
                  }}
                  placeholder="例如：林先生"
                />
                <small
                  className={
                    nicknameLength > 0 && (nicknameLength < 2 || nicknameLength > 80)
                      ? "is-invalid"
                      : ""
                  }
                >
                  {nicknameLength}/80 · 至少 2 个字符
                </small>
              </label>
            </div>
            <div className="onboarding-email">
              <span>登录邮箱</span>
              <strong>{props.email}</strong>
            </div>
          </>
        )}

        {props.step === 1 && (
          <>
            <header className="onboarding-head">
              <span>02 / QUICK GUIDE</span>
              <h2 id="onboarding-title">工作台快速指引</h2>
              <p id="onboarding-description">
                从平台佣金开始查询费率，再通过工具中心进入业务所需的外部工具。
              </p>
            </header>
            <div className="onboarding-guide-grid">
              <article>
                <i>佣</i>
                <strong>匹配平台佣金</strong>
                <span>按 Ozon 类目和售价档位，确定平台佣金率。</span>
              </article>
              <article>
                <i>联</i>
                <strong>使用业务插件</strong>
                <span>通过工具中心进入 AI、翻译、浏览器、选品和货源工具。</span>
              </article>
            </div>
            <div className="onboarding-tip">
              <span>推荐入口</span>
              <strong>平台佣金 → 工具中心</strong>
            </div>
          </>
        )}

        {props.step === 2 && (
          <>
            <header className="onboarding-head">
              <span>03 / READY</span>
              <h2 id="onboarding-title">准备就绪，开始经营</h2>
              <p id="onboarding-description">
                左侧导航随时切换工具；账户昵称可再次点击编辑，所有计算结果会保留在当前工作台。
              </p>
            </header>
            <div className="onboarding-ready">
              <div className="onboarding-ready-mark">
                <span />
                <span />
                <span />
              </div>
              <div>
                <strong>{props.nickname.trim() || "Ozon管家用户"}</strong>
                <span>{props.email}</span>
              </div>
              <ul>
                <li>从平台佣金开始查询 Ozon 类目费率</li>
                <li>通过工具中心进入需要的外部业务工具</li>
                <li>点击左上账户区域可修改昵称</li>
              </ul>
            </div>
          </>
        )}

        {props.error && (
          <p className="onboarding-error" role="alert">
            {props.error}
          </p>
        )}

        <footer className="onboarding-actions">
          <button
            type="button"
            className="onboarding-text-button"
            onClick={props.step === 0 ? props.onSkip : props.onBack}
            disabled={props.busy}
          >
            {props.step === 0 ? "稍后设置" : "上一步"}
          </button>
          <div>
            {props.step === 0 && (
              <button
                type="button"
                className="onboarding-primary"
                onClick={props.onNext}
                disabled={props.busy}
              >
                下一步
              </button>
            )}
            {props.step === 1 && (
              <button
                type="button"
                className="onboarding-primary"
                onClick={props.onContinueGuide}
                disabled={props.busy}
              >
                继续指引
              </button>
            )}
            {props.step === 2 && (
              <button
                type="button"
                className="onboarding-primary"
                onClick={props.onComplete}
                disabled={props.busy}
              >
                {props.busy ? "正在保存…" : "进入工作台"}
              </button>
            )}
          </div>
        </footer>
      </section>
    </div>
  );
}

function IssueFeedbackPanel(props: { userEmail: string }) {
  const categories = ["功能异常", "数据问题", "账号登录", "产品建议", "其他"];
  const statusLabels: Record<IssueFeedbackStatus, string> = {
    new: "待处理",
    in_progress: "处理中",
    resolved: "已解决",
    closed: "已关闭",
  };
  const [category, setCategory] = useState("功能异常");
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [contact, setContact] = useState(props.userEmail);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [items, setItems] = useState<IssueFeedbackRecord[]>([]);

  async function loadItems() {
    try {
      const data = await requestJson<IssueFeedbackRecord[]>(
        "/api/workbench/issue-feedback",
      );
      setItems(data);
    } catch {
      setItems([]);
    }
  }

  useEffect(() => {
    void loadItems();
  }, [props.userEmail]);

  async function submitIssue(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice("");
    setError("");
    if ([...subject.trim()].length < 4) {
      setError("问题标题至少需要 4 个字符");
      return;
    }
    if ([...description.trim()].length < 10) {
      setError("问题描述至少需要 10 个字符");
      return;
    }
    setBusy(true);
    try {
      const created = await requestJson<IssueFeedbackRecord>(
        "/api/workbench/issue-feedback",
        {
          method: "POST",
          body: JSON.stringify({
            category,
            subject: subject.trim(),
            description: description.trim(),
            contact: contact.trim() || null,
          }),
        },
      );
      setNotice(`反馈已提交，编号 #${created.id}`);
      setSubject("");
      setDescription("");
      setItems((current) => [created, ...current].slice(0, 5));
    } catch (submitError) {
      setError(errorMessage(submitError, "问题反馈提交失败"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <aside className="issue-feedback-panel">
      <header>
        <span>ISSUE FEEDBACK</span>
        <h2>问题反馈</h2>
        <p>扫码添加企微顾问，或直接提交问题，运营后台会统一跟进。</p>
      </header>

      <div className="issue-feedback-qr">
        <img
          src="/wecom-qr.png"
          alt="Ozon管家企业微信二维码"
          width="168"
          height="168"
          loading="lazy"
        />
        <div>
          <strong>扫码添加顾问</strong>
          <span>获取试用、接入和问题处理支持</span>
        </div>
      </div>

      <form onSubmit={submitIssue}>
        <label>
          问题类型
          <select
            value={category}
            onChange={(event) => setCategory(event.target.value)}
          >
            {categories.map((item) => (
              <option value={item} key={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
        <label>
          问题标题
          <input
            value={subject}
            maxLength={120}
            onChange={(event) => setSubject(event.target.value)}
            placeholder="简要描述遇到的问题"
          />
        </label>
        <label>
          问题详情
          <textarea
            value={description}
            maxLength={2000}
            onChange={(event) => setDescription(event.target.value)}
            placeholder="请描述操作步骤、页面位置和预期结果"
          />
        </label>
        <label>
          联系方式
          <input
            value={contact}
            maxLength={200}
            onChange={(event) => setContact(event.target.value)}
            placeholder="邮箱、电话或微信号"
          />
        </label>
        <button type="submit" disabled={busy}>
          {busy ? "正在提交…" : "提交问题反馈"}
        </button>
        {notice && <p className="issue-feedback-notice">{notice}</p>}
        {error && <p className="issue-feedback-error">{error}</p>}
      </form>

      {items.length > 0 && (
        <div className="issue-feedback-recent">
          <span>最近提交</span>
          {items.slice(0, 3).map((item) => (
            <div key={item.id}>
              <strong>#{item.id} {item.subject}</strong>
              <small className={`status-${item.status}`}>
                {statusLabels[item.status]}
              </small>
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}

function FeedbackTicker(props: { data: FeedbackPayload | null }) {
  const items = props.data?.items ?? [];
  const expanded =
    items.length >= 4
      ? items
      : items.length
        ? Array.from({ length: 4 }, (_, index) => items[index % items.length]!)
        : [];
  const loop = [...expanded, ...expanded];
  const duration = Math.max(12, props.data?.playback_seconds ?? 32);
  const panelRef = useRef<HTMLElement | null>(null);
  const dragRef = useRef<{
    pointerId: number;
    startX: number;
    startY: number;
    originX: number;
    originY: number;
    moved: boolean;
  } | null>(null);
  const suppressClickRef = useRef(false);
  const [open, setOpen] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [position, setPosition] = useState<{ x: number; y: number } | null>(
    null,
  );

  useEffect(() => {
    if (!open) return;
    const keepInsideViewport = () => {
      const rect = panelRef.current?.getBoundingClientRect();
      if (!rect) return;
      setPosition((current) => {
        if (!current) return current;
        return {
          x: Math.min(
            Math.max(12, current.x),
            Math.max(12, window.innerWidth - rect.width - 12),
          ),
          y: Math.min(
            Math.max(12, current.y),
            Math.max(12, window.innerHeight - rect.height - 12),
          ),
        };
      });
    };
    window.addEventListener("resize", keepInsideViewport);
    return () => window.removeEventListener("resize", keepInsideViewport);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const move = (event: PointerEvent) => {
      const drag = dragRef.current;
      if (!drag || drag.pointerId !== event.pointerId) return;
      const deltaX = event.clientX - drag.startX;
      const deltaY = event.clientY - drag.startY;
      if (!drag.moved && Math.hypot(deltaX, deltaY) > 4) {
        drag.moved = true;
        setDragging(true);
      }
      if (!drag.moved) return;
      event.preventDefault();
      const rect = panelRef.current?.getBoundingClientRect();
      const maxX = Math.max(12, window.innerWidth - (rect?.width ?? 380) - 12);
      const maxY = Math.max(12, window.innerHeight - (rect?.height ?? 330) - 12);
      setPosition({
        x: Math.min(Math.max(12, drag.originX + deltaX), maxX),
        y: Math.min(Math.max(12, drag.originY + deltaY), maxY),
      });
    };
    const end = (event: PointerEvent) => {
      const drag = dragRef.current;
      if (!drag || drag.pointerId !== event.pointerId) return;
      suppressClickRef.current = drag.moved && event.type === "pointerup";
      dragRef.current = null;
      setDragging(false);
    };
    window.addEventListener("pointermove", move, { passive: false });
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
    return () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
    };
  }, [open]);

  function toggleFeedbackPanel() {
    if (suppressClickRef.current) {
      suppressClickRef.current = false;
      return;
    }
    if (open) {
      setOpen(false);
      setDragging(false);
      dragRef.current = null;
      return;
    }
    const width = Math.min(380, window.innerWidth - 24);
    const height = Math.min(330, window.innerHeight - 24);
    setPosition({
      x: Math.max(12, window.innerWidth - width - 28),
      y: Math.max(12, Math.min(116, window.innerHeight - height - 24)),
    });
    setOpen(true);
  }

  function startDrag(event: ReactPointerEvent<HTMLButtonElement>) {
    if (!open || event.button !== 0 || !position) return;
    dragRef.current = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      originX: position.x,
      originY: position.y,
      moved: false,
    };
  }

  const summary = (
    <button
      type="button"
      className={`sidebar-feedback-summary${open ? " is-open" : ""}`}
      aria-expanded={open}
      aria-controls="sidebar-feedback-content"
      onClick={toggleFeedbackPanel}
      onPointerDown={startDrag}
    >
      <i>评</i>
      <span>用户评价</span>
      {open && <small>拖动 · 点击收起</small>}
    </button>
  );

  if (!open) {
    return (
      <section className="sidebar-feedback-section sidebar-feedback-marquee">
        {summary}
      </section>
    );
  }

  return createPortal(
    <section
      ref={panelRef}
      className={`sidebar-feedback-section sidebar-feedback-marquee is-floating${
        dragging ? " is-dragging" : ""
      }`}
      style={{
        left: `${position?.x ?? 12}px`,
        top: `${position?.y ?? 12}px`,
      }}
    >
      {summary}
      <div id="sidebar-feedback-content">
      {items.length ? (
        <div className="sidebar-feedback-viewport" aria-live="off">
          <div
            className="sidebar-feedback-track"
            style={{ animationDuration: `${duration}s` }}
          >
            {loop.map((item, index) => (
              <article key={`${item.id}-${index}`}>
                <span>{item.category}</span>
                <strong>{item.text}</strong>
              </article>
            ))}
          </div>
        </div>
      ) : (
        <p className="sidebar-feedback-empty">正在同步客户反馈…</p>
      )}
      </div>
    </section>,
    document.body,
  );
}

function WorkbenchWecomDock() {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [open]);

  return (
    <div className="workbench-wecom-dock">
      {open && (
        <aside
          id="workbench-wecom-panel"
          className="workbench-wecom-popover"
          role="dialog"
          aria-label="企业微信顾问"
        >
          <header>
            <div>
              <span>WECOM SUPPORT</span>
              <strong>企业微信顾问</strong>
            </div>
            <button
              type="button"
              aria-label="关闭企业微信二维码"
              onClick={() => setOpen(false)}
            >
              ×
            </button>
          </header>
          <div className="workbench-wecom-qr">
            <img
              src="/wecom-qr.png"
              alt="Ozon管家企业微信二维码"
              width="210"
              height="210"
            />
            <div>
              <strong>扫码添加企微顾问</strong>
              <span>获取产品咨询、接入指导与试用支持</span>
            </div>
          </div>
        </aside>
      )}
      <button
        type="button"
        className="workbench-wecom-button"
        aria-expanded={open}
        aria-controls="workbench-wecom-panel"
        aria-label={open ? "关闭企业微信顾问" : "打开企业微信顾问"}
        onClick={() => setOpen((current) => !current)}
      >
        <i aria-hidden="true">
          <svg viewBox="0 0 32 32">
            <path d="M13.4 5.7c-6.4 0-11.1 4.2-11.1 9.6 0 3 1.6 5.6 4.2 7.2l-1 3.9 4.4-2.2c1.1.3 2.3.4 3.5.4 6.4 0 11.1-4.2 11.1-9.5S19.8 5.7 13.4 5.7Z" />
            <path d="M22.3 13.5c5.2 0 9.2 3.4 9.2 7.8 0 2.4-1.3 4.5-3.4 6l.8 3.1-3.6-1.8c-.9.2-1.9.4-3 .4-5.2 0-9.2-3.4-9.2-7.7s4-7.8 9.2-7.8Z" />
          </svg>
        </i>
        <span>
          <strong>企微顾问</strong>
          <small>在线咨询</small>
        </span>
      </button>
    </div>
  );
}

function NumberField(props: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  step?: string;
}) {
  return (
    <label>
      {props.label}
      <input
        type="number"
        min="0"
        step={props.step ?? "0.01"}
        value={props.value}
        onChange={(event) => props.onChange(event.target.value)}
      />
    </label>
  );
}

function UnitField(props: {
  label: string;
  unit: string;
  value: string;
  onChange: (value: string) => void;
  min?: string;
  max?: string;
  step?: string;
}) {
  return (
    <label className="unit-field">
      {props.label}
      <span>
        <input
          type="number"
          min={props.min ?? "0"}
          max={props.max}
          step={props.step ?? "0.01"}
          value={props.value}
          onChange={(event) => props.onChange(event.target.value)}
        />
        <i>{props.unit}</i>
      </span>
    </label>
  );
}
