"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useId, useState } from "react";
import {
  CATEGORY_LABEL, COLOR_HEX, COLOR_LABEL, SEASON_LABEL, STYLE_LABEL, THICKNESS_LABEL, deleteItem, getItem, restoreItem, updateItem,
  type Item, type ItemAttributes,
} from "@/lib/items";
import { useMe } from "@/lib/use-me";
import screen from "../../screen.module.css";
import styles from "../closet.module.css";
import ItemFields, { missingFields, type Form } from "../item-fields";
import formStyles from "../item-form.module.css";

// SCR-220 아이템 상세 (FR-WRD-05). 속성 보기 → '수정'으로 고치기(바뀐 칸만 보냄) → '삭제'는 확인 후 30일 보관.
// 착용 정보·세탁 상태(v1.1)와 '이 옷으로 코디 추천받기'(SCR-300)는 해당 기능 일차에 붙인다.

const ATTRS: (keyof ItemAttributes)[] = [
  "name", "category", "subcategory", "color_primary", "color_secondary", "thickness", "seasons", "styles", "material", "waterproof", "windproof",
];

function toForm(item: Item): Form {
  const attrs = Object.fromEntries(ATTRS.map((k) => [k, item[k]])) as ItemAttributes;
  return { ...attrs, seasons: [...item.seasons], styles: [...item.styles], warmthOverride: item.warmth_is_manual ? item.warmth : null };
}

const same = (x: unknown, y: unknown) =>
  Array.isArray(x) && Array.isArray(y) ? [...x].sort().join(",") === [...y].sort().join(",") : (x ?? null) === (y ?? null);

function dateText(iso: string | null): string {
  return iso ? new Date(iso).toLocaleDateString("ko-KR", { month: "long", day: "numeric" }) : "";
}

export default function ItemDetail({ id }: { id: string }) {
  const router = useRouter();
  const me = useMe({ requireLogin: `/closet/${id}`, requireConsent: true });
  const uid = useId();
  const [item, setItem] = useState<Item | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<Form | null>(null); // null이면 보기 상태
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (me.kind !== "user") return;
    getItem(id).then((r) => (r.ok ? setItem(r.data) : setError(r.status === 404 ? "옷을 찾을 수 없어요. 이미 지웠을 수 있어요." : r.message)));
  }, [id, me.kind]);

  async function save() {
    if (!item || !form) return;
    const missing = missingFields(form);
    if (missing.length) return setError(`${missing.join(", ")}을(를) 골라 주세요.`);
    const before = toForm(item);
    const body: Record<string, unknown> = {};
    for (const k of ATTRS) if (!same(form[k], before[k])) body[k] = k === "name" ? form.name.trim() : k === "material" ? form.material?.trim() || null : form[k];
    if (form.warmthOverride !== before.warmthOverride) body.warmth = form.warmthOverride;
    if (Object.keys(body).length === 0) return setForm(null);
    setBusy(true);
    const r = await updateItem(item.id, body);
    setBusy(false);
    if (!r.ok) return setError(r.message);
    setItem(r.data);
    setForm(null);
    setError(null);
  }

  async function remove() {
    if (!item) return;
    setBusy(true);
    const r = await deleteItem(item.id);
    setBusy(false);
    if (!r.ok) return setError(r.message);
    router.push(`/closet?deleted=${encodeURIComponent(item.name)}`);
  }

  async function restore() {
    if (!item) return;
    setBusy(true);
    const r = await restoreItem(item.id);
    setBusy(false);
    if (r.ok) setItem(r.data);
    else setError(r.message);
  }

  const back = (
    <Link href="/closet" className={styles.headLink}>
      ← 옷장
    </Link>
  );

  if (me.kind === "error" || (error && !item)) {
    return (
      <main className={`${styles.main} ${styles.narrow}`}>
        {back}
        <p role="alert" className={screen.error}>
          {me.kind === "error" ? me.message : error}
        </p>
      </main>
    );
  }
  if (!item) {
    return (
      <main className={`${styles.main} ${styles.narrow}`}>
        <div className={screen.card} aria-busy="true" />
      </main>
    );
  }

  const set = (p: Partial<Form>) => setForm((f) => (f ? { ...f, ...p } : f));
  return (
    <main className={`${styles.main} ${styles.narrow}`}>
      {back}
      <div className={styles.photo} style={{ background: COLOR_HEX[item.color_primary] }}>
        {/* eslint-disable-next-line @next/next/no-img-element -- 서명 URL이라 next/image 최적화를 쓰지 않는다 */}
        <img src={item.image.display_url} alt={`${item.name} 사진`} />
      </div>

      {item.status === "deleted" ? (
        <section className={styles.confirm}>
          <p className={styles.emptyTitle}>삭제한 옷이에요</p>
          <p className={screen.muted}>{dateText(item.restorable_until)}까지 복구할 수 있어요. 그 뒤에는 사진까지 지워져요.</p>
          <button type="button" className={screen.primary} disabled={busy} onClick={() => void restore()}>
            복구하기
          </button>
        </section>
      ) : form ? (
        <form
          className={formStyles.form}
          onSubmit={(e) => {
            e.preventDefault();
            void save();
          }}
        >
          <h1 className={formStyles.title}>옷 정보 수정</h1>
          <ItemFields form={form} set={set} uid={uid} />
          {error && (
            <p role="alert" className={screen.error}>
              {error}
            </p>
          )}
          <div className={styles.actions}>
            <button type="submit" className={screen.primary} disabled={busy}>
              {busy ? "저장하는 중…" : "저장"}
            </button>
            <button type="button" className={screen.secondary} disabled={busy} onClick={() => setForm(null)}>
              취소
            </button>
          </div>
        </form>
      ) : (
        <>
          <h1 className={screen.title}>{item.name}</h1>
          <dl className={styles.attrs}>
            <dt>종류</dt>
            <dd>
              {CATEGORY_LABEL[item.category]} · {item.subcategory_name}
            </dd>
            <dt>색</dt>
            <dd>
              <span className={styles.swatchLine}>
                <span className={styles.dot} style={{ background: COLOR_HEX[item.color_primary] }} aria-hidden="true" />
                {COLOR_LABEL[item.color_primary]}
                {item.color_secondary && ` · ${COLOR_LABEL[item.color_secondary]}`}
              </span>
            </dd>
            <dt>두께</dt>
            <dd>{THICKNESS_LABEL[item.thickness]}</dd>
            <dt>보온 지수</dt>
            <dd>
              {item.warmth} / 5 {item.warmth_is_manual ? "(직접 지정)" : "(자동 계산)"}
            </dd>
            <dt>계절</dt>
            <dd>{item.seasons.map((s) => SEASON_LABEL[s]).join(", ")}</dd>
            {item.styles.length > 0 && (
              <>
                <dt>스타일</dt>
                <dd>{item.styles.map((s) => STYLE_LABEL[s]).join(", ")}</dd>
              </>
            )}
            {item.material && (
              <>
                <dt>소재</dt>
                <dd>{item.material}</dd>
              </>
            )}
            {(item.waterproof || item.windproof) && (
              <>
                <dt>기능</dt>
                <dd>{[item.waterproof && "방수", item.windproof && "방풍"].filter(Boolean).join(", ")}</dd>
              </>
            )}
            <dt>등록일</dt>
            <dd>{dateText(item.created_at)}</dd>
          </dl>

          {error && (
            <p role="alert" className={screen.error}>
              {error}
            </p>
          )}

          {confirming ? (
            <section className={styles.confirm} aria-live="polite">
              <p className={styles.emptyTitle}>이 옷을 삭제할까요?</p>
              <p className={screen.muted}>추천에서 바로 빠지고, 30일 안에는 &lsquo;삭제한 옷&rsquo;에서 복구할 수 있어요.</p>
              <div className={styles.actions}>
                <button type="button" className={`${styles.danger} ${styles.dangerFill}`} disabled={busy} onClick={() => void remove()}>
                  삭제
                </button>
                <button type="button" className={screen.secondary} disabled={busy} onClick={() => setConfirming(false)}>
                  취소
                </button>
              </div>
            </section>
          ) : (
            <div className={styles.actions}>
              <button type="button" className={screen.primary} onClick={() => setForm(toForm(item))}>
                수정
              </button>
              <button type="button" className={styles.danger} onClick={() => setConfirming(true)}>
                삭제
              </button>
            </div>
          )}
        </>
      )}
    </main>
  );
}
