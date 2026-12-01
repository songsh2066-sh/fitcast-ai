"use client";

import { useId, useState } from "react";
import { saveItem, type AnalyzeResult, type ItemAttributes } from "@/lib/items";
import screen from "../../screen.module.css";
import ItemFields, { EMPTY_FORM, missingFields, type Form } from "../item-fields";
import styles from "../item-form.module.css";

// SCR-211 의류 등록: 태깅 확인 (FR-WRD-03). AI가 읽은 값을 보여 주고, 사용자가 고친 뒤 저장한다.
// 신뢰도 0.7 미만 속성은 '확인 필요'로 표시한다. 사용자가 바꾼 속성은 edited_fields로 보내 '자동 태깅 수정률'을 잰다.

export type ReviewTarget = { itemId: string; uploadKey: string; imageUrl: string | null; fileName: string; analysis: AnalyzeResult | null };

function initialForm(a: AnalyzeResult | null): Form {
  const s = a?.is_clothing ? a.suggestion : null;
  return s ? { ...s, styles: [...s.styles], seasons: [...s.seasons], warmthOverride: null } : { ...EMPTY_FORM };
}

const same = (x: unknown, y: unknown) =>
  Array.isArray(x) && Array.isArray(y) ? [...x].sort().join(",") === [...y].sort().join(",") : (x ?? null) === (y ?? null);

/** AI 제안과 달라진 속성 이름. 직접 입력(제안 없음)이면 빈 목록. */
export function editedFields(form: Form, suggestion: ItemAttributes | null): string[] {
  if (!suggestion) return [];
  const keys = Object.keys(suggestion) as (keyof ItemAttributes)[];
  const out: string[] = keys.filter((k) => !same(form[k], suggestion[k]));
  if (form.warmthOverride !== null) out.push("warmth");
  return out;
}

export default function Review({ target, index, total, onDone }: { target: ReviewTarget; index: number; total: number; onDone: (result: "saved" | "skipped") => void }) {
  const a = target.analysis;
  const suggestion = a?.is_clothing ? a.suggestion : null;
  const [form, setForm] = useState<Form>(() => initialForm(a));
  const [direct, setDirect] = useState(false); // '옷을 찾지 못했어요' 뒤 직접 입력
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const uid = useId();

  const review = new Set(suggestion ? a?.needs_review ?? [] : []);
  const missing = missingFields(form);

  const set = (p: Partial<Form>) => setForm((f) => ({ ...f, ...p }));

  async function save() {
    if (missing.length) {
      setError(`${missing.join(", ")}을(를) 골라 주세요.`);
      return;
    }
    setSaving(true);
    setError(null);
    const { warmthOverride, ...attrs } = form;
    const r = await saveItem({
      ...attrs,
      name: attrs.name.trim(),
      material: attrs.material?.trim() ? attrs.material.trim() : null,
      color_secondary: attrs.color_secondary && attrs.color_secondary !== attrs.color_primary ? attrs.color_secondary : null,
      id: target.itemId,
      upload_key: target.uploadKey,
      warmth: warmthOverride,
      ai_confidence: suggestion ? a?.confidence ?? null : null,
      edited_fields: editedFields(form, suggestion),
    });
    setSaving(false);
    if (r.ok) onDone("saved");
    else setError(r.message);
  }

  const badge = (field: string) => (review.has(field) ? <span className={styles.badge}>확인 필요</span> : null);

  const notClothing = a !== null && !a.is_clothing && !direct;
  return (
    <section className={styles.wrap} aria-labelledby={`${uid}-title`}>
      <div className={styles.head}>
        <h2 id={`${uid}-title`} className={styles.title}>
          옷 정보 확인
        </h2>
        {total > 1 && (
          <span className={styles.progress} aria-label={`${total}장 중 ${index + 1}번째`}>
            <span className="num">{index + 1}</span> / <span className="num">{total}</span>
          </span>
        )}
      </div>

      <div className={styles.photo}>
        {target.imageUrl ? (
          // eslint-disable-next-line @next/next/no-img-element -- 서명 URL이라 next/image 최적화를 쓰지 않는다
          <img src={target.imageUrl} alt={`${target.fileName} 사진`} />
        ) : (
          <span className={styles.noPhoto}>미리보기 없음</span>
        )}
      </div>

      {a?.multiple_items && <p className={styles.notice}>여러 벌이 보여요. 가장 크게 보이는 옷 기준으로 읽었어요. 한 벌씩 찍으면 더 정확해요.</p>}
      {a && a.possible_duplicates.length > 0 && <p className={styles.notice}>이미 등록한 &lsquo;{a.possible_duplicates[0].name}&rsquo;와 비슷해요. 같은 옷이면 건너뛰어 주세요.</p>}
      {a === null && <p className={styles.notice}>AI가 옷 정보를 읽지 못해 직접 입력해 주세요.</p>}

      {notClothing ? (
        <div className={styles.fail}>
          <p className={styles.failTitle}>옷을 찾지 못했어요</p>
          <p className={screen.muted}>옷이 잘 보이게 다시 찍거나, 직접 입력해서 저장할 수 있어요.</p>
          <div className={styles.actions}>
            <button type="button" className={screen.primary} onClick={() => setDirect(true)}>
              직접 입력
            </button>
            <button type="button" className={screen.secondary} onClick={() => onDone("skipped")}>
              이 사진 건너뛰기
            </button>
          </div>
        </div>
      ) : (
        <form
          className={styles.form}
          onSubmit={(e) => {
            e.preventDefault();
            void save();
          }}
        >
          <ItemFields form={form} set={set} badge={badge} uid={uid} />

          {error && (
            <p role="alert" className={screen.error}>
              {error}
            </p>
          )}

          <div className={styles.actions}>
            <button type="submit" className={screen.primary} disabled={saving}>
              {saving ? "저장하는 중…" : "저장"}
            </button>
            <button type="button" className={screen.secondary} disabled={saving} onClick={() => onDone("skipped")}>
              이 사진 건너뛰기
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
