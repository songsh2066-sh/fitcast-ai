"use client";

import { useMemo, type ReactNode } from "react";
import {
  CATEGORY_LABEL, COLOR_HEX, COLOR_LABEL, SEASON_LABEL, STYLE_LABEL, SUBCATEGORY_INFO, SUBCATEGORY_LABEL, THICKNESS_LABEL,
  warmthOf, type ItemAttributes,
} from "@/lib/items";
import styles from "./item-form.module.css";

// 옷 속성 입력 칸 묶음. 등록 확인(SCR-211)과 아이템 상세 수정(SCR-220)이 함께 쓴다.

export type Form = ItemAttributes & { warmthOverride: number | null };

export const EMPTY_FORM: Form = {
  name: "", category: "", subcategory: "", color_primary: "", color_secondary: null, thickness: "medium", seasons: [], styles: [],
  material: null, waterproof: false, windproof: false, warmthOverride: null,
};

/** 저장 전에 꼭 채워야 하는 칸 중 비어 있는 것 (화면 이름). */
export function missingFields(form: Form): string[] {
  return [
    !form.name.trim() && "이름",
    !form.category && "종류",
    !form.subcategory && "세부 종류",
    !form.color_primary && "색",
    form.seasons.length === 0 && "계절",
  ].filter(Boolean) as string[];
}

function toggle(list: string[], v: string): string[] {
  return list.includes(v) ? list.filter((x) => x !== v) : [...list, v];
}

type Props = { form: Form; set: (p: Partial<Form>) => void; badge?: (field: string) => ReactNode; uid: string };

export default function ItemFields({ form, set, badge = () => null, uid }: Props) {
  const subs = useMemo(() => Object.keys(SUBCATEGORY_INFO).filter((k) => SUBCATEGORY_INFO[k][0] === form.category), [form.category]);
  const autoWarmth = form.subcategory ? warmthOf(form.subcategory, form.thickness) : null;
  return (
    <>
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
    </>
  );
}
