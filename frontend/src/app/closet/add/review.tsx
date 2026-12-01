"use client";

import { useId, useMemo, useState } from "react";
import {
  CATEGORY_LABEL, COLOR_HEX, COLOR_LABEL, SEASON_LABEL, STYLE_LABEL, SUBCATEGORY_INFO, SUBCATEGORY_LABEL, THICKNESS_LABEL,
  saveItem, warmthOf, type AnalyzeResult, type ItemAttributes,
} from "@/lib/items";
import screen from "../../screen.module.css";
import styles from "./review.module.css";

// SCR-211 의류 등록: 태깅 확인 (FR-WRD-03). AI가 읽은 값을 보여 주고, 사용자가 고친 뒤 저장한다.
// 신뢰도 0.7 미만 속성은 '확인 필요'로 표시한다. 사용자가 바꾼 속성은 edited_fields로 보내 '자동 태깅 수정률'을 잰다.

export type ReviewTarget = { itemId: string; uploadKey: string; imageUrl: string | null; fileName: string; analysis: AnalyzeResult | null };

type Form = ItemAttributes & { warmthOverride: number | null };

const EMPTY: Form = {
  name: "", category: "", subcategory: "", color_primary: "", color_secondary: null, thickness: "medium", seasons: [], styles: [],
  material: null, waterproof: false, windproof: false, warmthOverride: null,
};

function initialForm(a: AnalyzeResult | null): Form {
  const s = a?.is_clothing ? a.suggestion : null;
  return s ? { ...s, styles: [...s.styles], seasons: [...s.seasons], warmthOverride: null } : { ...EMPTY };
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

function toggle(list: string[], v: string): string[] {
  return list.includes(v) ? list.filter((x) => x !== v) : [...list, v];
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
  const subs = useMemo(() => Object.keys(SUBCATEGORY_INFO).filter((k) => SUBCATEGORY_INFO[k][0] === form.category), [form.category]);
  const autoWarmth = form.subcategory ? warmthOf(form.subcategory, form.thickness) : null;
  const missing = [
    !form.name.trim() && "이름",
    !form.category && "종류",
    !form.subcategory && "세부 종류",
    !form.color_primary && "색",
    form.seasons.length === 0 && "계절",
  ].filter(Boolean) as string[];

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
          <label className={styles.field}>
            <span className={styles.label}>이름</span>
            <input className={styles.input} value={form.name} maxLength={30} onChange={(e) => set({ name: e.target.value })} placeholder="예: 네이비 울 코트" />
          </label>

          <div className={styles.pair}>
            <label className={styles.field}>
              <span className={styles.label}>
                종류 <span className={styles.req}>(필수)</span> {badge("category")}
              </span>
              <select
                className={styles.input}
                value={form.category}
                onChange={(e) => {
                  const category = e.target.value;
                  const first = Object.keys(SUBCATEGORY_INFO).find((k) => SUBCATEGORY_INFO[k][0] === category) ?? "";
                  set({ category, subcategory: SUBCATEGORY_INFO[form.subcategory]?.[0] === category ? form.subcategory : first });
                }}
              >
                <option value="" disabled>
                  고르기
                </option>
                {Object.entries(CATEGORY_LABEL).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label className={styles.field}>
              <span className={styles.label}>세부 종류 {badge("subcategory")}</span>
              <select className={styles.input} value={form.subcategory} disabled={!form.category} onChange={(e) => set({ subcategory: e.target.value })}>
                {!form.category && <option value="">종류 먼저</option>}
                {subs.map((k) => (
                  <option key={k} value={k}>
                    {SUBCATEGORY_LABEL[k]}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <fieldset className={styles.group}>
            <legend className={styles.label}>색 {badge("color_primary")}</legend>
            <div className={styles.swatches}>
              {Object.keys(COLOR_LABEL).map((c) => (
                <label key={c} className={styles.swatch} title={COLOR_LABEL[c]}>
                  <input type="radio" name={`${uid}-color`} value={c} checked={form.color_primary === c} onChange={() => set({ color_primary: c })} />
                  <span className={styles.dot} style={{ background: COLOR_HEX[c] }} aria-hidden="true" />
                  <span className={styles.swatchName}>{COLOR_LABEL[c]}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className={styles.group}>
            <legend className={styles.label}>두께 {badge("thickness")}</legend>
            <div className={styles.chips}>
              {Object.entries(THICKNESS_LABEL).map(([k, v]) => (
                <label key={k} className={styles.chip}>
                  <input type="radio" name={`${uid}-thick`} value={k} checked={form.thickness === k} onChange={() => set({ thickness: k })} />
                  <span>{v}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className={styles.group}>
            <legend className={styles.label}>계절 {badge("seasons")}</legend>
            <div className={styles.chips}>
              {Object.entries(SEASON_LABEL).map(([k, v]) => (
                <label key={k} className={styles.chip}>
                  <input type="checkbox" checked={form.seasons.includes(k)} onChange={() => set({ seasons: toggle(form.seasons, k) })} />
                  <span>{v}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className={styles.group}>
            <legend className={styles.label}>스타일 (선택)</legend>
            <div className={styles.chips}>
              {Object.entries(STYLE_LABEL).map(([k, v]) => (
                <label key={k} className={styles.chip}>
                  <input type="checkbox" checked={form.styles.includes(k)} onChange={() => set({ styles: toggle(form.styles, k) })} />
                  <span>{v}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <label className={styles.field}>
            <span className={styles.label}>소재 (선택) {badge("material")}</span>
            <input className={styles.input} value={form.material ?? ""} maxLength={30} onChange={(e) => set({ material: e.target.value })} placeholder="예: 울, 데님, 면" />
          </label>

          <div className={styles.chips}>
            <label className={styles.chip}>
              <input type="checkbox" checked={form.waterproof} onChange={(e) => set({ waterproof: e.target.checked })} />
              <span>방수</span>
            </label>
            <label className={styles.chip}>
              <input type="checkbox" checked={form.windproof} onChange={(e) => set({ windproof: e.target.checked })} />
              <span>방풍</span>
            </label>
          </div>

          <label className={styles.field}>
            <span className={styles.label}>보온 지수 (1~5)</span>
            <select
              className={styles.input}
              value={form.warmthOverride ?? ""}
              onChange={(e) => set({ warmthOverride: e.target.value ? Number(e.target.value) : null })}
            >
              <option value="">{autoWarmth ? `자동 계산: ${autoWarmth}` : "자동 계산 (세부 종류를 고르면 표시)"}</option>
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>
                  직접 지정: {n}
                </option>
              ))}
            </select>
          </label>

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
