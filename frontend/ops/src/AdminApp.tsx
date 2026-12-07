import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";

import { FRONTEND_ERROR_MESSAGE } from "../../shared/frontendError";

type SiteKey = "hry" | "ozon";
type LeadStatus = "new" | "contacted" | "qualified" | "won" | "lost";

interface AdminUser {
  username: string;
}

interface Lead {
  id: number;
  site: SiteKey;
  name: string;
  company: string;
  phone: string;
  email: string | null;
  market: string;
  message: string | null;
  source: string;
  status: LeadStatus;
  landing_page: string | null;
  landing_url: string | null;
  keyword: string | null;
  bd_vid: string | null;
  utm_source: string | null;
  utm_campaign: string | null;
  utm_term: string | null;
  referrer: string | null;
  assigned_to: string | null;
  notes: string | null;
  next_follow_up_at: string | null;
  contacted_at: string | null;
  consent_version: string | null;
  consented_at: string | null;
  privacy_policy_url: string | null;
  anonymized_at: string | null;
  created_at: string;
}

interface LeadList {
  items: Lead[];
  total: number;
  page: number;
  page_size: number;
}

interface CountItem {
  label: string;
  count: number;
}

interface Stats {
  total: number;
  today: number;
  last_7_days: number;
  last_30_days: number;
  sites: CountItem[];
  statuses: CountItem[];
  top_keywords: CountItem[];
}

interface ConversionEvent {
  id: number;
  lead_id: number;
  event_type: "form" | "qualified" | "deal";
  new_type: number | null;
  logid_url: string;
  status: "pending" | "success" | "partial" | "failed" | "skipped";
  attempt_count: number;
  http_status: number | null;
  response_body: string | null;
  error_message: string | null;
  sent_at: string | null;
  created_at: string;
  updated_at: string | null;
}

interface FeedbackItem {
  id: number;
  text: string;
  category: string;
  enabled: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string | null;
}

interface FeedbackPayload {
  items: FeedbackItem[];
  display_count: number;
  playback_seconds: number;
}

type IssueFeedbackStatus = "new" | "in_progress" | "resolved" | "closed";

interface IssueFeedback {
  id: number;
  user_id: number;
  user_email: string;
  category: string;
  subject: string;
  description: string;
  contact: string | null;
  status: IssueFeedbackStatus;
  admin_notes: string | null;
  created_at: string;
  updated_at: string | null;
}

const statusLabels: Record<LeadStatus, string> = {
  new: "待跟进",
  contacted: "已联系",
  qualified: "有意向",
  won: "已成交",
  lost: "无效",
};

const siteLabels: Record<SiteKey, string> = {
  hry: "Ozon管家推广",
  ozon: "Ozon管家招商",
};

const conversionLabels: Record<ConversionEvent["event_type"], string> = {
  form: "表单提交",
  qualified: "有效咨询",
  deal: "成交",
};

const conversionStatusLabels: Record<ConversionEvent["status"], string> = {
  pending: "等待回传",
  success: "回传成功",
  partial: "部分成功",
  failed: "回传失败",
  skipped: "未回传",
};

const issueStatusLabels: Record<IssueFeedbackStatus, string> = {
  new: "待处理",
  in_progress: "处理中",
  resolved: "已解决",
  closed: "已关闭",
};

const emptyStats: Stats = {
  total: 0,
  today: 0,
  last_7_days: 0,
  last_30_days: 0,
  sites: [],
  statuses: [],
  top_keywords: [],
};

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  try {
    const response = await fetch(url, {
      credentials: "include",
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...init?.headers,
      },
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(FRONTEND_ERROR_MESSAGE);
    }
    return data as T;
  } catch {
    throw new Error(FRONTEND_ERROR_MESSAGE);
  }
}

function formatDate(value: string | null): string {
  if (!value) return "—";
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function toDateInput(value: string | null): string {
  if (!value) return "";
  return value.slice(0, 16);
}

export default function AdminApp() {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [checking, setChecking] = useState(true);
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [privacyConsent, setPrivacyConsent] = useState(false);
  const [loginError, setLoginError] = useState("");
  const [stats, setStats] = useState<Stats>(emptyStats);
  const [leads, setLeads] = useState<LeadList>({
    items: [],
    total: 0,
    page: 1,
    page_size: 20,
  });
  const [site, setSite] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [keyword, setKeyword] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<Lead | null>(null);
  const [detailStatus, setDetailStatus] = useState<LeadStatus>("new");
  const [assignedTo, setAssignedTo] = useState("");
  const [notes, setNotes] = useState("");
  const [nextFollowUp, setNextFollowUp] = useState("");
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [conversions, setConversions] = useState<ConversionEvent[]>([]);
  const [conversionsLoading, setConversionsLoading] = useState(false);
  const [feedback, setFeedback] = useState<FeedbackPayload>({
    items: [],
    display_count: 8,
    playback_seconds: 32,
  });
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackBusy, setFeedbackBusy] = useState(false);
  const [feedbackText, setFeedbackText] = useState("");
  const [feedbackCategory, setFeedbackCategory] = useState("客户反馈");
  const [feedbackSortOrder, setFeedbackSortOrder] = useState("0");
  const [issues, setIssues] = useState<IssueFeedback[]>([]);
  const [issuesLoading, setIssuesLoading] = useState(false);
  const [issueBusy, setIssueBusy] = useState(false);

  const queryString = useMemo(() => {
    const params = new URLSearchParams();
    params.set("site", site);
    if (statusFilter !== "all") params.set("status", statusFilter);
    if (search.trim()) params.set("q", search.trim());
    if (keyword.trim()) params.set("keyword", keyword.trim());
    if (dateFrom) params.set("date_from", dateFrom);
    if (dateTo) params.set("date_to", dateTo);
    return params;
  }, [dateFrom, dateTo, keyword, search, site, statusFilter]);

  async function refresh(page = leads.page) {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams(queryString);
      params.set("page", String(page));
      params.set("page_size", String(leads.page_size));
      const [nextStats, nextLeads] = await Promise.all([
        requestJson<Stats>(`/api/admin/stats?site=${encodeURIComponent(site)}`),
        requestJson<LeadList>(`/api/admin/leads?${params.toString()}`),
      ]);
      setStats(nextStats);
      setLeads(nextLeads);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    requestJson<AdminUser>("/api/admin/me")
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setChecking(false));
  }, []);

  useEffect(() => {
    if (user) {
      void refresh(1);
      void loadFeedback();
      void loadIssues();
    }
    // The filters are intentionally applied through the refresh action.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  async function loadFeedback() {
    setFeedbackLoading(true);
    try {
      const data = await requestJson<FeedbackPayload>("/api/admin/feedback");
      setFeedback(data);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setFeedbackLoading(false);
    }
  }

  async function loadIssues() {
    setIssuesLoading(true);
    try {
      const data = await requestJson<IssueFeedback[]>(
        "/api/admin/issue-feedback",
      );
      setIssues(data);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setIssuesLoading(false);
    }
  }

  function updateIssueDraft(
    id: number,
    patch: Partial<IssueFeedback>,
  ) {
    setIssues((current) =>
      current.map((item) =>
        item.id === id ? { ...item, ...patch } : item,
      ),
    );
  }

  async function saveIssue(item: IssueFeedback) {
    setIssueBusy(true);
    setError("");
    try {
      const updated = await requestJson<IssueFeedback>(
        `/api/admin/issue-feedback/${item.id}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            status: item.status,
            admin_notes: item.admin_notes?.trim() || null,
          }),
        },
      );
      setIssues((current) =>
        current.map((entry) =>
          entry.id === updated.id ? updated : entry,
        ),
      );
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setIssueBusy(false);
    }
  }

  async function createFeedback(event: FormEvent) {
    event.preventDefault();
    if (feedbackText.trim().length < 4) {
      setError("反馈内容至少需要 4 个字符");
      return;
    }
    setFeedbackBusy(true);
    setError("");
    try {
      await requestJson<FeedbackItem>("/api/admin/feedback", {
        method: "POST",
        body: JSON.stringify({
          text: feedbackText.trim(),
          category: feedbackCategory.trim() || "客户反馈",
          enabled: true,
          sort_order: Number(feedbackSortOrder) || 0,
        }),
      });
      setFeedbackText("");
      setFeedbackSortOrder("0");
      await loadFeedback();
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setFeedbackBusy(false);
    }
  }

  function updateFeedbackDraft(
    id: number,
    patch: Partial<FeedbackItem>,
  ) {
    setFeedback((current) => ({
      ...current,
      items: current.items.map((item) =>
        item.id === id ? { ...item, ...patch } : item,
      ),
    }));
  }

  async function saveFeedbackItem(item: FeedbackItem) {
    setFeedbackBusy(true);
    setError("");
    try {
      const updated = await requestJson<FeedbackItem>(
        `/api/admin/feedback/${item.id}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            text: item.text.trim(),
            category: item.category.trim(),
            enabled: item.enabled,
            sort_order: item.sort_order,
          }),
        },
      );
      setFeedback((current) => ({
        ...current,
        items: current.items.map((entry) =>
          entry.id === updated.id ? updated : entry,
        ),
      }));
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setFeedbackBusy(false);
    }
  }

  async function deleteFeedbackItem(id: number) {
    if (!window.confirm("确定删除这条使用反馈吗？")) return;
    setFeedbackBusy(true);
    setError("");
    try {
      await requestJson(`/api/admin/feedback/${id}`, { method: "DELETE" });
      await loadFeedback();
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setFeedbackBusy(false);
    }
  }

  async function saveFeedbackSettings() {
    setFeedbackBusy(true);
    setError("");
    try {
      const data = await requestJson<FeedbackPayload>(
        "/api/admin/feedback/settings",
        {
          method: "PATCH",
          body: JSON.stringify({
            display_count: feedback.display_count,
            playback_seconds: feedback.playback_seconds,
          }),
        },
      );
      setFeedback(data);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setFeedbackBusy(false);
    }
  }

  async function handleLogin(event: FormEvent) {
    event.preventDefault();
    setLoginError("");
    if (!privacyConsent) {
      setLoginError("请先阅读并勾选隐私政策");
      return;
    }
    try {
      const nextUser = await requestJson<AdminUser>("/api/admin/login", {
        method: "POST",
        body: JSON.stringify({ username, password, consent: privacyConsent }),
      });
      setUser(nextUser);
      setPassword("");
    } catch {
      setLoginError(FRONTEND_ERROR_MESSAGE);
    }
  }

  async function logout() {
    await fetch("/api/admin/logout", {
      method: "DELETE",
      credentials: "include",
    });
    setUser(null);
    setSelected(null);
  }

  function openLead(lead: Lead) {
    setConversions([]);
    setSelected(lead);
    setDetailStatus(lead.status);
    setAssignedTo(lead.assigned_to || "");
    setNotes(lead.notes || "");
    setNextFollowUp(toDateInput(lead.next_follow_up_at));
    void loadConversions(lead.id);
  }

  async function loadConversions(leadId: number) {
    setConversionsLoading(true);
    try {
      const events = await requestJson<ConversionEvent[]>(
        `/api/admin/leads/${leadId}/conversions`,
      );
      setConversions(events);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
      setConversions([]);
    } finally {
      setConversionsLoading(false);
    }
  }

  async function retryConversion(eventType: ConversionEvent["event_type"]) {
    if (!selected) return;
    try {
      await requestJson(
        `/api/admin/leads/${selected.id}/conversions/${eventType}/retry`,
        { method: "POST" },
      );
      window.setTimeout(() => void loadConversions(selected.id), 1500);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    }
  }

  async function saveLead() {
    if (!selected) return;
    setSaving(true);
    setError("");
    try {
      const updated = await requestJson<Lead>(
        `/api/admin/leads/${selected.id}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            status: detailStatus,
            assigned_to: assignedTo || null,
            notes: notes || null,
            next_follow_up_at: nextFollowUp
              ? new Date(nextFollowUp).toISOString()
              : null,
          }),
        },
      );
      setSelected(updated);
      setLeads((current) => ({
        ...current,
        items: current.items.map((item) =>
          item.id === updated.id ? updated : item,
        ),
      }));
      await refresh(leads.page);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setSaving(false);
    }
  }

  async function handlePrivacyAction(mode: "anonymize" | "delete") {
    if (!selected) return;
    const message =
      mode === "delete"
        ? `确定彻底删除“${selected.name}”的线索及回传记录吗？此操作不可恢复。`
        : `确定匿名化“${selected.name}”的电话、邮箱和需求内容吗？`;
    if (!window.confirm(message)) return;

    setDeleting(true);
    setError("");
    try {
      await requestJson<{ success: boolean }>(
        `/api/admin/leads/${selected.id}?mode=${mode}`,
        { method: "DELETE" },
      );
      setSelected(null);
      await refresh(1);
    } catch {
      setError(FRONTEND_ERROR_MESSAGE);
    } finally {
      setDeleting(false);
    }
  }

  function exportLeads() {
    window.location.href = `/api/admin/leads/export.csv?${queryString.toString()}`;
  }

  if (checking) {
    return <div className="admin-loading">正在验证登录状态…</div>;
  }

  if (!user) {
    return (
      <main className="login-shell">
        <header className="admin-login-topbar">
          <a className="admin-login-brand" href="/promo/">
            <span className="admin-login-mark">O</span>
            <span>
              <strong>Ozon管家</strong>
              <small>Admin Console</small>
            </span>
          </a>
          <a className="admin-login-home" href="/promo/">返回首页</a>
        </header>

        <section className="admin-login-stage">
          <div className="admin-login-intro">
            <h1><span>数据运营</span>，放心交给 Ozon管家</h1>
            <p>统一查看推广与招商两个页面的客户提交。</p>
          </div>

        <section className="login-card">
          <aside className="login-side">
            <div className="login-brand">
              <span>OZON KEEPER ADMIN</span>
              <h1>线索管理中心</h1>
              <p>集中查看推广页与招商页客户提交，统一跟进线索状态与广告归因。</p>
            </div>
            <ul>
              <li>推广与招商线索统一管理</li>
              <li>百度关键词与 UTM 来源追踪</li>
              <li>跟进状态、备注与数据导出</li>
            </ul>
          </aside>

          <div className="login-form-panel">
            <div className="login-form-head">
              <span>ADMIN SIGN IN</span>
              <h2>管理员登录</h2>
              <p>使用后台账号进入线索管理中心。</p>
            </div>
            <form onSubmit={handleLogin}>
              <label>
                用户名
                <input
                  autoComplete="username"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                />
              </label>
              <label>
                密码
                <input
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </label>
                <label className="admin-privacy-consent">
                  <input
                    type="checkbox"
                    checked={privacyConsent}
                    onChange={(event) => setPrivacyConsent(event.target.checked)}
                    required
                  />
                  <span>
                    我已阅读并同意
                    <a href="/privacy/" target="_blank" rel="noopener">
                      《隐私政策》
                    </a>
                    ，同意为管理员身份验证处理账号信息。
                  </span>
                </label>
              {loginError && <p className="form-error">{loginError}</p>}
                <button
                  className="primary-button"
                  type="submit"
                  disabled={!privacyConsent}
                >
                登录后台
              </button>
            </form>
            <div className="login-links">
              <a href="/promo/">查看推广页面</a>
              <a href="/recruit/">查看招商页面</a>
              <a href="/privacy/">隐私政策</a>
            </div>
          </div>
        </section>
        </section>

        <footer className="admin-login-footer">
          <span>© 2026 Ozon管家</span>
          <a href="/promo/">Ozon管家推广</a>
          <a href="/recruit/">招商合作</a>
          <a href="/privacy/">隐私政策</a>
        </footer>
      </main>
    );
  }

  const totalPages = Math.max(1, Math.ceil(leads.total / leads.page_size));

  return (
    <div className="admin-shell">
      <aside className="admin-sidebar">
        <a className="admin-brand" href="/ops/">
          <span>OZON KEEPER</span>
          <strong>线索中心</strong>
        </a>
        <nav>
          <a className="active" href="/ops/">数据看板</a>
          <a href="#feedback-management">使用反馈</a>
          <a href="#issue-feedback-management">问题反馈</a>
          <a href="/promo/" target="_blank" rel="noreferrer">Ozon管家推广</a>
          <a href="/recruit/" target="_blank" rel="noreferrer">Ozon管家招商</a>
        </nav>
        <div className="sidebar-account">
          <span>{user.username}</span>
          <button type="button" onClick={logout}>退出登录</button>
        </div>
      </aside>

      <main className="admin-main">
        <header className="admin-header">
          <div>
            <p>LEAD OPERATIONS</p>
            <h1>客户线索看板</h1>
          </div>
          <button className="outline-button" type="button" onClick={exportLeads}>
            导出 CSV
          </button>
        </header>

        {error && <div className="notice error">{error}</div>}

        <section id="feedback-management" className="panel feedback-admin-panel">
          <div className="feedback-admin-head">
            <div className="panel-title">
              <h2>使用反馈弹幕</h2>
              <span>WORKBENCH LIVE FEEDBACK</span>
            </div>
            <div className="feedback-settings">
              <label>
                展示数量
                <input
                  type="number"
                  min="1"
                  max="20"
                  value={feedback.display_count}
                  onChange={(event) =>
                    setFeedback((current) => ({
                      ...current,
                      display_count: Number(event.target.value),
                    }))
                  }
                />
              </label>
              <label>
                循环秒数
                <input
                  type="number"
                  min="12"
                  max="120"
                  value={feedback.playback_seconds}
                  onChange={(event) =>
                    setFeedback((current) => ({
                      ...current,
                      playback_seconds: Number(event.target.value),
                    }))
                  }
                />
              </label>
              <button
                className="outline-button"
                type="button"
                disabled={feedbackBusy}
                onClick={() => void saveFeedbackSettings()}
              >
                保存设置
              </button>
            </div>
          </div>

          <form className="feedback-create-form" onSubmit={createFeedback}>
            <input
              value={feedbackText}
              maxLength={240}
              onChange={(event) => setFeedbackText(event.target.value)}
              placeholder="输入一条客户第一人称体验，例如：类目佣金查询让我找费率更快。"
            />
            <input
              value={feedbackCategory}
              maxLength={40}
              onChange={(event) => setFeedbackCategory(event.target.value)}
              placeholder="分类"
            />
            <input
              type="number"
              min="0"
              value={feedbackSortOrder}
              onChange={(event) => setFeedbackSortOrder(event.target.value)}
              placeholder="排序"
            />
            <button
              className="primary-button"
              type="submit"
              disabled={feedbackBusy}
            >
              添加反馈
            </button>
          </form>

          <div className="feedback-admin-list">
            {feedbackLoading && <p className="empty-copy">正在加载反馈内容…</p>}
            {!feedbackLoading && feedback.items.map((item) => (
              <article key={item.id} className={item.enabled ? "" : "is-disabled"}>
                <label className="feedback-enabled">
                  <input
                    type="checkbox"
                    checked={item.enabled}
                    onChange={(event) =>
                      updateFeedbackDraft(item.id, {
                        enabled: event.target.checked,
                      })
                    }
                  />
                  <span>{item.enabled ? "展示中" : "已停用"}</span>
                </label>
                <input
                  className="feedback-text-input"
                  value={item.text}
                  maxLength={240}
                  onChange={(event) =>
                    updateFeedbackDraft(item.id, { text: event.target.value })
                  }
                />
                <input
                  className="feedback-category-input"
                  value={item.category}
                  maxLength={40}
                  onChange={(event) =>
                    updateFeedbackDraft(item.id, {
                      category: event.target.value,
                    })
                  }
                />
                <input
                  className="feedback-sort-input"
                  type="number"
                  min="0"
                  value={item.sort_order}
                  onChange={(event) =>
                    updateFeedbackDraft(item.id, {
                      sort_order: Number(event.target.value),
                    })
                  }
                />
                <div className="feedback-row-actions">
                  <button
                    type="button"
                    disabled={feedbackBusy}
                    onClick={() => void saveFeedbackItem(item)}
                  >
                    保存
                  </button>
                  <button
                    className="danger"
                    type="button"
                    disabled={feedbackBusy}
                    onClick={() => void deleteFeedbackItem(item.id)}
                  >
                    删除
                  </button>
                </div>
              </article>
            ))}
          </div>
          <p className="feedback-admin-note">
            反馈内容会直接进入工作台循环弹幕。请使用真实、可核验的功能体验，不填写虚构客户身份、收益或效果承诺。
          </p>
        </section>

        <section id="issue-feedback-management" className="panel issue-admin-panel">
          <div className="feedback-admin-head">
            <div className="panel-title">
              <h2>问题反馈</h2>
              <span>WORKBENCH ISSUE SUPPORT</span>
            </div>
            <button
              className="outline-button"
              type="button"
              disabled={issuesLoading}
              onClick={() => void loadIssues()}
            >
              {issuesLoading ? "刷新中…" : "刷新反馈"}
            </button>
          </div>

          <div className="issue-admin-list">
            {issuesLoading && <p className="empty-copy">正在加载问题反馈…</p>}
            {!issuesLoading && !issues.length && (
              <p className="empty-copy">暂无问题反馈</p>
            )}
            {!issuesLoading && issues.map((item) => (
              <article key={item.id}>
                <header>
                  <div>
                    <span>#{item.id} · {item.category}</span>
                    <h3>{item.subject}</h3>
                  </div>
                  <select
                    value={item.status}
                    onChange={(event) =>
                      updateIssueDraft(item.id, {
                        status: event.target.value as IssueFeedbackStatus,
                      })
                    }
                  >
                    {Object.entries(issueStatusLabels).map(([value, label]) => (
                      <option value={value} key={value}>{label}</option>
                    ))}
                  </select>
                </header>
                <p>{item.description}</p>
                <div className="issue-admin-meta">
                  <span>用户：{item.user_email}</span>
                  <span>联系方式：{item.contact || "未填写"}</span>
                  <span>提交：{formatDate(item.created_at)}</span>
                </div>
                <label>
                  后台备注
                  <textarea
                    value={item.admin_notes || ""}
                    onChange={(event) =>
                      updateIssueDraft(item.id, {
                        admin_notes: event.target.value,
                      })
                    }
                    placeholder="记录处理结果、复现信息或后续计划"
                    rows={3}
                  />
                </label>
                <footer>
                  <span className={`issue-status status-${item.status}`}>
                    {issueStatusLabels[item.status]}
                  </span>
                  <button
                    className="primary-button"
                    type="button"
                    disabled={issueBusy}
                    onClick={() => void saveIssue(item)}
                  >
                    保存处理结果
                  </button>
                </footer>
              </article>
            ))}
          </div>
        </section>

        <section className="metric-grid">
          <article><span>全部线索</span><strong>{stats.total}</strong></article>
          <article><span>今日新增</span><strong>{stats.today}</strong></article>
          <article><span>近 7 天</span><strong>{stats.last_7_days}</strong></article>
          <article><span>近 30 天</span><strong>{stats.last_30_days}</strong></article>
        </section>

        <section className="insight-grid">
          <article className="panel">
            <div className="panel-title">
              <h2>站点线索</h2>
              <span>VERSION SPLIT</span>
            </div>
            {stats.sites.length ? stats.sites.map((item) => (
              <div className="bar-row" key={item.label}>
                <span>{siteLabels[item.label as SiteKey] || item.label}</span>
                <div><i style={{ width: `${Math.max(5, (item.count / Math.max(stats.total, 1)) * 100)}%` }} /></div>
                <strong>{item.count}</strong>
              </div>
            )) : <p className="empty-copy">暂无站点数据</p>}
          </article>
          <article className="panel">
            <div className="panel-title">
              <h2>跟进状态</h2>
              <span>FOLLOW-UP</span>
            </div>
            {stats.statuses.length ? stats.statuses.map((item) => (
              <div className="bar-row" key={item.label}>
                <span>{statusLabels[item.label as LeadStatus] || item.label}</span>
                <div><i style={{ width: `${Math.max(5, (item.count / Math.max(stats.total, 1)) * 100)}%` }} /></div>
                <strong>{item.count}</strong>
              </div>
            )) : <p className="empty-copy">暂无跟进数据</p>}
          </article>
          <article className="panel keyword-panel">
            <div className="panel-title">
              <h2>热门关键词</h2>
              <span>BAIDU SEARCH</span>
            </div>
            {stats.top_keywords.length ? stats.top_keywords.map((item) => (
              <div className="keyword-row" key={item.label}>
                <span>{item.label}</span><strong>{item.count}</strong>
              </div>
            )) : <p className="empty-copy">暂无关键词数据</p>}
          </article>
        </section>

        <section className="panel leads-panel">
          <div className="filter-bar">
            <select value={site} onChange={(event) => setSite(event.target.value)}>
              <option value="all">全部版本</option>
              <option value="hry">Ozon管家推广</option>
              <option value="ozon">Ozon管家招商</option>
            </select>
            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              <option value="all">全部状态</option>
              {Object.entries(statusLabels).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="姓名、公司、电话" />
            <input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="百度关键词" />
            <input type="date" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} />
            <input type="date" value={dateTo} onChange={(event) => setDateTo(event.target.value)} />
            <button className="primary-button" type="button" onClick={() => void refresh(1)}>
              查询
            </button>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>站点</th>
                  <th>客户</th>
                  <th>联系方式</th>
                  <th>关键词 / 落地页</th>
                  <th>状态</th>
                  <th>提交时间</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {leads.items.map((lead) => (
                  <tr key={lead.id}>
                    <td><span className={`site-badge ${lead.site}`}>{siteLabels[lead.site]}</span></td>
                    <td>
                      <strong>{lead.name}</strong>
                      <small>{lead.company}</small>
                    </td>
                    <td>
                      <span>{lead.phone}</span>
                      <small>{lead.email || "未填写邮箱"}</small>
                    </td>
                    <td>
                      <span>{lead.keyword || "直接访问"}</span>
                      <small>{lead.landing_page || "—"}</small>
                    </td>
                    <td><span className={`status-badge ${lead.status}`}>{statusLabels[lead.status]}</span></td>
                    <td>{formatDate(lead.created_at)}</td>
                    <td><button className="text-button" type="button" onClick={() => openLead(lead)}>查看</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!loading && !leads.items.length && <p className="empty-copy table-empty">暂无符合条件的线索</p>}
            {loading && <p className="empty-copy table-empty">正在加载…</p>}
          </div>

          <div className="pagination">
            <span>共 {leads.total} 条，第 {leads.page} / {totalPages} 页</span>
            <div>
              <button type="button" disabled={leads.page <= 1} onClick={() => void refresh(leads.page - 1)}>上一页</button>
              <button type="button" disabled={leads.page >= totalPages} onClick={() => void refresh(leads.page + 1)}>下一页</button>
            </div>
          </div>
        </section>
      </main>

      {selected && (
        <div className="drawer-backdrop" onClick={() => setSelected(null)}>
          <aside className="lead-drawer" onClick={(event) => event.stopPropagation()}>
            <div className="drawer-head">
              <div>
                <span className={`site-badge ${selected.site}`}>{siteLabels[selected.site]}</span>
                <h2>{selected.name}</h2>
                <p>{selected.company}</p>
              </div>
              <button type="button" onClick={() => setSelected(null)}>关闭</button>
            </div>
            <div className="contact-block">
              <a href={`tel:${selected.phone}`}>{selected.phone}</a>
              {selected.email && <a href={`mailto:${selected.email}`}>{selected.email}</a>}
            </div>
            <dl className="detail-list">
              <div><dt>需求</dt><dd>{selected.message || "未填写"}</dd></div>
              <div><dt>目标市场</dt><dd>{selected.market}</dd></div>
              <div><dt>百度关键词</dt><dd>{selected.keyword || "直接访问"}</dd></div>
              <div><dt>落地页</dt><dd>{selected.landing_page || "—"}</dd></div>
              <div><dt>点击 URL</dt><dd className="url-value">{selected.landing_url || "—"}</dd></div>
              <div><dt>bd_vid</dt><dd>{selected.bd_vid || "—"}</dd></div>
              <div><dt>同意时间</dt><dd>{formatDate(selected.consented_at)}</dd></div>
              <div>
                <dt>政策版本</dt>
                <dd>
                  {selected.consent_version || "—"}
                  {selected.privacy_policy_url && (
                    <a href={selected.privacy_policy_url} target="_blank" rel="noreferrer">
                      查看政策
                    </a>
                  )}
                </dd>
              </div>
              <div><dt>提交时间</dt><dd>{formatDate(selected.created_at)}</dd></div>
            </dl>
            <section className="conversion-panel">
              <div className="conversion-head">
                <h3>百度转化回传</h3>
                {conversionsLoading && <span>读取中…</span>}
              </div>
              {conversions.length ? conversions.map((event) => (
                <div className="conversion-row" key={event.id}>
                  <div>
                    <strong>{conversionLabels[event.event_type]}</strong>
                    <small>
                      newType：{event.new_type ?? "未配置"} · 尝试 {event.attempt_count} 次
                    </small>
                  </div>
                  <span className={`conversion-status ${event.status}`}>
                    {conversionStatusLabels[event.status]}
                  </span>
                  {event.status === "failed" || event.status === "skipped" ? (
                    <button type="button" onClick={() => void retryConversion(event.event_type)}>
                      重试
                    </button>
                  ) : null}
                  {event.error_message && <p>{event.error_message}</p>}
                </div>
              )) : !conversionsLoading && (
                <p className="empty-copy">暂无百度回传记录</p>
              )}
            </section>
            <div className="follow-up-form">
              <label>
                跟进状态
                <select value={detailStatus} onChange={(event) => setDetailStatus(event.target.value as LeadStatus)}>
                  {Object.entries(statusLabels).map(([value, label]) => (
                    <option key={value} value={value}>{label}</option>
                  ))}
                </select>
              </label>
              <label>
                负责人
                <input value={assignedTo} onChange={(event) => setAssignedTo(event.target.value)} />
              </label>
              <label>
                下次跟进
                <input type="datetime-local" value={nextFollowUp} onChange={(event) => setNextFollowUp(event.target.value)} />
              </label>
              <label>
                跟进备注
                <textarea rows={6} value={notes} onChange={(event) => setNotes(event.target.value)} />
              </label>
              <button className="primary-button" type="button" disabled={saving} onClick={() => void saveLead()}>
                {saving ? "保存中…" : "保存跟进结果"}
              </button>
            </div>
            <section className="privacy-actions">
              <h3>数据权利处理</h3>
              <p>匿名化会移除客户身份和联系方式，并保留匿名统计；彻底删除不可恢复。</p>
              <div>
                <button
                  type="button"
                  disabled={deleting || Boolean(selected.anonymized_at)}
                  onClick={() => void handlePrivacyAction("anonymize")}
                >
                  {selected.anonymized_at ? "已匿名化" : "匿名化客户数据"}
                </button>
                <button
                  className="danger"
                  type="button"
                  disabled={deleting}
                  onClick={() => void handlePrivacyAction("delete")}
                >
                  彻底删除线索
                </button>
              </div>
            </section>
          </aside>
        </div>
      )}
    </div>
  );
}
