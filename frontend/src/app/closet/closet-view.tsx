"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useId, useState } from "react";
import { CATEGORY_LABEL, COLOR_HEX, COLOR_LABEL, SEASON_LABEL, listItems, type Item, type ItemCounts } from "@/lib/items";
import { useMe } from "@/lib/use-me";
import screen from "../screen.module.css";
import styles from "./closet.module.css";

// SCR-200 옷장 (FR-WRD-04). 대분류 탭, 계절·색 필터, 이름 검색, 정렬을 조합하면 모두 만족하는 옷만 보여 준다.
// 계절·색은 여러 개를 고르면 하나라도 맞는 옷. 목록은 30벌씩 '더 보기'로 이어 받는다.

const SORT_LABEL: Record<string, string> = { recent: "최근 등록순", most_worn: "착용 많은 순", least_worn: "착용 적은 순" };

type Filters = { category: string; season: string[]; color: string[]; q: string; sort: string };
const NO_FILTERS: Filters = { category: "", season: [], color: [], q: "", sort: "recent" };

function toggle(list: string[], v: string): string[] {
  return list.includes(v) ? list.filter((x) => x !== v) : [...list, v];
}

type Page = { key: string; items: Item[]; counts: ItemCounts | null; cursor: string | null; error: string | null };

export default function ClosetView() {
  const me = useMe({ requireLogin: "/closet", requireConsent: true });
  const uid = useId();
  const router = useRouter();
  const deletedName = useSearchParams().get("deleted"); // 상세 화면에서 삭제하고 돌아오면 안내한다
  const [filters, setFilters] = useState<Filters>(NO_FILTERS);
  const [query, setQuery] = useState(""); // 입력 중인 검색어 (0.3초 멈추면 적용)
  const [page, setPage] = useState<Page>({ key: "", items: [], counts: null, cursor: null, error: null });
  const [moreLoading, setMoreLoading] = useState(false);
  const [panel, setPanel] = useState(false);
  const key = JSON.stringify(filters);
  const loading = page.key !== key || moreLoading; // 받아 온 목록이 지금 필터의 것이 아니면 불러오는 중
  const { items, counts, cursor, error } = page;

  useEffect(() => {
    const t = setTimeout(() => setFilters((f) => (f.q === query.trim() ? f : { ...f, q: query.trim() })), 300);
    return () => clearTimeout(t);
  }, [query]);

  useEffect(() => {
    if (me.kind !== "user") return;
    let alive = true;
    listItems(filters).then((r) => {
      if (!alive) return;
      setPage((p) =>
        r.ok
          ? { key, items: r.data.items, counts: r.data.counts, cursor: r.data.next_cursor, error: null }
          : { ...p, key, error: r.message },
      );
    });
    return () => {
      alive = false;
    };
  }, [filters, key, me.kind]);

  async function more() {
    if (!cursor) return;
    setMoreLoading(true);
    const r = await listItems({ ...filters, cursor });
    setMoreLoading(false);
    setPage((p) => (r.ok ? { ...p, items: [...p.items, ...r.data.items], cursor: r.data.next_cursor } : { ...p, error: r.message }));
  }

  const set = (p: Partial<Filters>) => setFilters((f) => ({ ...f, ...p }));
  const filterCount = filters.season.length + filters.color.length;
  const filtered = Boolean(filters.category || filterCount || filters.q);
  const reset = () => {
    setQuery("");
    setFilters(NO_FILTERS);
  };

  if (me.kind === "error") {
    return (
      <main className={screen.main}>
        <p role="alert" className={screen.error}>
          {me.message}
        </p>
      </main>
    );
  }
  if (me.kind !== "user") {
    return (
      <main className={styles.main}>
        <div className={screen.card} aria-busy="true" />
      </main>
    );
  }

  return (
    <main className={styles.main}>
      <div className={styles.head}>
        <h1 className={screen.title}>
          옷장 {counts && <span className={styles.total}>{counts.all}벌</span>}
        </h1>
        <Link href="/my" className={styles.headLink}>
          마이
        </Link>
      </div>

      {deletedName && (
        <p className={styles.notice} role="status">
          &lsquo;{deletedName}&rsquo;을(를) 삭제했어요. 30일 안에 복구할 수 있어요.{" "}
          <Link href="/closet/deleted" className={styles.inlineLink}>
            삭제한 옷 보기
          </Link>{" "}
          <button type="button" className={styles.textBtn} onClick={() => router.replace("/closet")}>
            닫기
          </button>
        </p>
      )}

      <label className={styles.search}>
        <span className={styles.srOnly}>옷 이름으로 찾기</span>
        <input type="search" value={query} maxLength={30} placeholder="옷 이름으로 찾기" onChange={(e) => setQuery(e.target.value)} />
      </label>

      <div className={styles.tabs} role="group" aria-label="종류">
        {[["", "전체"], ...Object.entries(CATEGORY_LABEL)].map(([k, v]) => (
          <button key={k || "all"} type="button" className={styles.tab} aria-pressed={filters.category === k} onClick={() => set({ category: k })}>
            {v} <span className="num">{counts ? (k ? counts[k as keyof ItemCounts] : counts.all) : ""}</span>
          </button>
        ))}
      </div>

      <div className={styles.tools}>
        <button type="button" className={styles.filterBtn} aria-expanded={panel} aria-controls={`${uid}-panel`} onClick={() => setPanel((x) => !x)}>
          필터{filterCount > 0 && <span className={styles.count}>{filterCount}</span>}
        </button>
        <label className={styles.sort}>
          <span className={styles.srOnly}>정렬</span>
          <select value={filters.sort} onChange={(e) => set({ sort: e.target.value })}>
            {Object.entries(SORT_LABEL).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
      </div>

      {panel && (
        <div id={`${uid}-panel`} className={styles.panel}>
          <fieldset className={styles.group}>
            <legend className={styles.legend}>계절 (하나라도 맞으면)</legend>
            <div className={styles.chips}>
              {Object.entries(SEASON_LABEL).map(([k, v]) => (
                <button key={k} type="button" className={styles.chip} aria-pressed={filters.season.includes(k)} onClick={() => set({ season: toggle(filters.season, k) })}>
                  {v}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset className={styles.group}>
            <legend className={styles.legend}>색 (하나라도 맞으면)</legend>
            <div className={styles.chips}>
              {Object.entries(COLOR_LABEL).map(([k, v]) => (
                <button key={k} type="button" className={styles.chip} aria-pressed={filters.color.includes(k)} onClick={() => set({ color: toggle(filters.color, k) })}>
                  <span className={styles.dot} style={{ background: COLOR_HEX[k] }} aria-hidden="true" />
                  {v}
                </button>
              ))}
            </div>
          </fieldset>
          {filterCount > 0 && (
            <button type="button" className={styles.textBtn} onClick={() => set({ season: [], color: [] })}>
              필터 초기화
            </button>
          )}
        </div>
      )}

      {error && (
        <p role="alert" className={screen.error}>
          {error}
        </p>
      )}

      {!loading && items.length === 0 && !error && (
        <div className={styles.empty}>
          {filtered ? (
            <>
              <p className={styles.emptyTitle}>조건에 맞는 옷이 없어요</p>
              <button type="button" className={screen.secondary} onClick={reset}>
                필터 초기화
              </button>
            </>
          ) : (
            <>
              <p className={styles.emptyTitle}>첫 옷을 등록해 보세요</p>
              <p className={screen.muted}>사진을 올리면 AI가 종류·색·두께를 읽어 줘요.</p>
              <Link href="/closet/add" className={screen.primary}>
                옷 사진 올리기
              </Link>
            </>
          )}
        </div>
      )}

      <ul className={styles.grid} aria-busy={loading}>
        {items.map((it) => (
          <li key={it.id}>
            <Link href={`/closet/${it.id}`} className={styles.card}>
              <span className={styles.thumb} style={{ background: COLOR_HEX[it.color_primary] }}>
                {/* eslint-disable-next-line @next/next/no-img-element -- 서명 URL이라 next/image 최적화를 쓰지 않는다 */}
                <img src={it.image.thumb_url} alt="" loading="lazy" />
                {it.status === "laundry" && <span className={styles.laundry}>세탁 중</span>}
              </span>
              <span className={styles.name}>{it.name}</span>
              <span className={styles.meta}>
                {it.subcategory_name} · 보온 {it.warmth}
                {it.wear_count > 0 && ` · ${it.wear_count}회 착용`}
              </span>
            </Link>
          </li>
        ))}
      </ul>

      {cursor && (
        <button type="button" className={screen.secondary} disabled={loading} onClick={() => void more()}>
          {loading ? "불러오는 중…" : "더 보기"}
        </button>
      )}

      <Link href="/closet/deleted" className={styles.trashLink}>
        삭제한 옷 (30일 동안 복구 가능)
      </Link>

      <Link href="/closet/add" className={styles.fab} aria-label="옷 등록">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" aria-hidden="true">
          <path d="M12 5v14M5 12h14" />
        </svg>
      </Link>
    </main>
  );
}
