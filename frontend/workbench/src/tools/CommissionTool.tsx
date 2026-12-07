import { useEffect, useMemo, useState } from "react";

import { FRONTEND_ERROR_MESSAGE } from "../../../shared/frontendError";
import { commissionTierForRub, toNumber } from "./calculations";

type CommissionMode = "RFBS" | "FBP";
type CommissionTiers = [number, number, number];

interface CommissionCategory {
  id: string;
  level1: string;
  level2: string;
  rfbs: CommissionTiers;
}

interface RawNode {
  id?: string;
  label?: string;
  value?: string;
  children?: RawNode[];
}

interface FbpOverride {
  tiers: CommissionTiers;
}

const PAGE_SIZE = 25;
const FBP_STORAGE_KEY = "ozon-manager-fbp-commission-overrides-v1";

function parseTier(value: string | undefined): number | null {
  if (!value) return null;
  const [tierText, rateText] = value.split(",", 2);
  const tier = Number(tierText);
  const rate = Number(rateText);
  if (![1, 2, 3].includes(tier) || !Number.isFinite(rate)) return null;
  return rate;
}

function parseTree(raw: RawNode[]): CommissionCategory[] {
  const categories: CommissionCategory[] = [];
  for (const level1 of raw) {
    for (const level2 of level1.children ?? []) {
      const byTier: Array<number | null> = [null, null, null];
      for (const tierNode of level2.children ?? []) {
        const [tierText] = String(tierNode.value ?? "").split(",", 2);
        const tier = Number(tierText);
        const rate = parseTier(tierNode.value);
        if (tier >= 1 && tier <= 3 && rate !== null) {
          byTier[tier - 1] = rate;
        }
      }
      if (byTier.every((rate) => rate !== null)) {
        categories.push({
          id: String(level2.id ?? `${level1.id}-${level2.label}`),
          level1: String(level1.label ?? "未分类"),
          level2: String(level2.label ?? "未分类"),
          rfbs: byTier as CommissionTiers,
        });
      }
    }
  }
  return categories;
}

function loadFbpOverrides(): Record<string, FbpOverride> {
  try {
    const raw = window.localStorage.getItem(FBP_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as Record<string, FbpOverride>) : {};
  } catch {
    return {};
  }
}

function formatPercent(value: number | null | undefined): string {
  return value === null || value === undefined ? "--" : `${value.toFixed(2)}%`;
}

export default function CommissionTool(props: {
  rubPerCny: number;
  onUseRate: (rate: number, category: string) => void;
}) {
  const [categories, setCategories] = useState<CommissionCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [mode, setMode] = useState<CommissionMode>("RFBS");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [salePriceRub, setSalePriceRub] = useState("1280");
  const [selectedId, setSelectedId] = useState("");
  const [fbpOverrides, setFbpOverrides] =
    useState<Record<string, FbpOverride>>(loadFbpOverrides);

  useEffect(() => {
    fetch("/ozon-commission-tree.json")
      .then(async (response) => {
        if (!response.ok) throw new Error(FRONTEND_ERROR_MESSAGE);
        return (await response.json()) as RawNode[];
      })
      .then((data) => {
        const parsed = parseTree(data);
        setCategories(parsed);
        setSelectedId(parsed[0]?.id ?? "");
      })
      .catch(() => {
        setLoadError(FRONTEND_ERROR_MESSAGE);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    window.localStorage.setItem(FBP_STORAGE_KEY, JSON.stringify(fbpOverrides));
  }, [fbpOverrides]);

  const filtered = useMemo(() => {
    const keyword = query.trim().toLowerCase();
    if (!keyword) return categories;
    return categories.filter(
      (category) =>
        category.level1.toLowerCase().includes(keyword) ||
        category.level2.toLowerCase().includes(keyword),
    );
  }, [categories, query]);

  useEffect(() => {
    setPage(1);
  }, [query, mode]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const pageItems = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const selected = categories.find((item) => item.id === selectedId) ?? null;
  const tierIndex = commissionTierForRub(toNumber(salePriceRub));
  const selectedTiers =
    mode === "RFBS" ? selected?.rfbs : fbpOverrides[selectedId]?.tiers;
  const selectedRate = selectedTiers?.[tierIndex] ?? null;

  function updateSelectedFbpTier(tier: 0 | 1 | 2, value: string) {
    if (!selected) return;
    setFbpOverrides((current) => {
      const existing = current[selected.id]?.tiers ?? [...selected.rfbs];
      const tiers = [...existing] as CommissionTiers;
      tiers[tier] = Math.max(0, toNumber(value));
      return { ...current, [selected.id]: { tiers } };
    });
  }

  return (
    <section className="wb-page commission-page">
      <header className="tool-hero commission-hero">
        <div>
          <span>OZON COMMISSION</span>
          <h1>平台佣金</h1>
          <p>
            本地检索 Ozon 类目与三档佣金，按商品售价自动匹配 RFBS 费率，并可将佣金率应用到定价与利润计算。
          </p>
        </div>
        <div className="tool-hero-metrics">
          <article>
            <strong>25</strong>
            <span>一级类目</span>
          </article>
          <article>
            <strong>{categories.length || 542}</strong>
            <span>二级类目</span>
          </article>
          <article>
            <strong>3</strong>
            <span>售价档位</span>
          </article>
        </div>
      </header>

      <div className="commission-layout">
        <section className="commission-browser">
          <header className="tool-panel-head">
            <div>
              <span>LOCAL COMMISSION TREE</span>
              <h2>类目佣金查询</h2>
            </div>
            <div className="tool-mode-switch">
              {(["RFBS", "FBP"] as const).map((item) => (
                <button
                  type="button"
                  className={mode === item ? "active" : ""}
                  key={item}
                  onClick={() => setMode(item)}
                >
                  {item}
                </button>
              ))}
            </div>
          </header>

          <div className="commission-toolbar">
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="搜索一级或二级类目"
            />
            <label>
              商品售价
              <span>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={salePriceRub}
                  onChange={(event) => setSalePriceRub(event.target.value)}
                />
                <i>₽</i>
              </span>
            </label>
          </div>

          {mode === "FBP" && (
            <p className="commission-mode-note">
              FBP 三档费率不在公开类目成本树中。选择类目后录入费率，数据仅保存在当前浏览器。
            </p>
          )}

          {loading && <div className="tool-state">正在加载本地佣金类目…</div>}
          {loadError && <div className="tool-state is-error">{loadError}</div>}

          {!loading && !loadError && (
            <>
              <div className="commission-table-wrap">
                <table className="commission-table">
                  <thead>
                    <tr>
                      <th>类目</th>
                      <th>≤ 1500₽</th>
                      <th>1501–5000₽</th>
                      <th>&gt; 5000₽</th>
                      <th>当前档</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pageItems.map((category) => {
                      const tiers =
                        mode === "RFBS"
                          ? category.rfbs
                          : fbpOverrides[category.id]?.tiers;
                      return (
                        <tr
                          className={
                            selectedId === category.id ? "is-selected" : ""
                          }
                          key={category.id}
                          onClick={() => setSelectedId(category.id)}
                        >
                          <td>
                            <strong>{category.level2}</strong>
                            <span>{category.level1}</span>
                          </td>
                          <td>{formatPercent(tiers?.[0])}</td>
                          <td>{formatPercent(tiers?.[1])}</td>
                          <td>{formatPercent(tiers?.[2])}</td>
                          <td>
                            <em>{formatPercent(tiers?.[tierIndex])}</em>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <footer className="tool-pagination">
                <span>
                  共 {filtered.length} 个类目 · 第 {page}/{totalPages} 页
                </span>
                <div>
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((value) => Math.max(1, value - 1))}
                  >
                    上一页
                  </button>
                  <button
                    type="button"
                    disabled={page >= totalPages}
                    onClick={() =>
                      setPage((value) => Math.min(totalPages, value + 1))
                    }
                  >
                    下一页
                  </button>
                </div>
              </footer>
            </>
          )}
        </section>

        <aside className="commission-detail">
          <span>SELECTED CATEGORY</span>
          {selected ? (
            <>
              <div className="commission-detail-title">
                <small>{selected.level1}</small>
                <h2>{selected.level2}</h2>
              </div>
              <div className="commission-rate-focus">
                <span>当前售价对应佣金率</span>
                <strong>{formatPercent(selectedRate)}</strong>
                <small>
                  ₽ {toNumber(salePriceRub).toFixed(2)} · 第 {tierIndex + 1} 档
                </small>
              </div>
              <div className="commission-breakdown">
                <div>
                  <span>预估佣金</span>
                  <b>
                    ₽{" "}
                    {(
                      toNumber(salePriceRub) *
                      ((selectedRate ?? 0) / 100)
                    ).toFixed(2)}
                  </b>
                </div>
                <div>
                  <span>折合人民币</span>
                  <b>
                    ¥{" "}
                    {(
                      (toNumber(salePriceRub) *
                        ((selectedRate ?? 0) / 100)) /
                      Math.max(0.000001, props.rubPerCny)
                    ).toFixed(2)}
                  </b>
                </div>
              </div>

              {mode === "FBP" && (
                <div className="fbp-editor">
                  <span>本地 FBP 费率设置</span>
                  {(["≤ 1500₽", "1501–5000₽", "> 5000₽"] as const).map(
                    (label, index) => (
                      <label key={label}>
                        {label}
                        <span>
                          <input
                            type="number"
                            min="0"
                            max="100"
                            step="0.01"
                            value={
                              fbpOverrides[selected.id]?.tiers[index] ?? ""
                            }
                            onChange={(event) =>
                              updateSelectedFbpTier(
                                index as 0 | 1 | 2,
                                event.target.value,
                              )
                            }
                            placeholder="请输入"
                          />
                          <i>%</i>
                        </span>
                      </label>
                    ),
                  )}
                </div>
              )}

              <button
                className="tool-primary-button"
                type="button"
                disabled={selectedRate === null}
                onClick={() =>
                  props.onUseRate(
                    selectedRate ?? 0,
                    `${selected.level1} / ${selected.level2}`,
                  )
                }
              >
                使用 {formatPercent(selectedRate)} 佣金
              </button>
              <p className="tool-source-note">
                本地佣金树快照下载于 2026-12-06。RFBS 数据来自公开类目成本树；
                FBP 为本地录入，正式核算前请以 Ozon 后台为准。
              </p>
            </>
          ) : (
            <div className="tool-state">请选择一个类目</div>
          )}
        </aside>
      </div>
    </section>
  );
}
