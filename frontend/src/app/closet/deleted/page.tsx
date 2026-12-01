"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { COLOR_HEX, listItems, restoreItem, type Item } from "@/lib/items";
import { useMe } from "@/lib/use-me";
import screen from "../../screen.module.css";
import styles from "../closet.module.css";

// 삭제한 옷 (FR-WRD-05). 삭제 후 30일 동안 보이고 '복구'로 옷장에 되돌린다. 30일이 지나면 목록에서 사라진다.

function until(iso: string | null): string {
  return iso ? new Date(iso).toLocaleDateString("ko-KR", { month: "long", day: "numeric" }) : "";
}

export default function DeletedItemsPage() {
  const me = useMe({ requireLogin: "/closet/deleted", requireConsent: true });
  const [items, setItems] = useState<Item[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [restored, setRestored] = useState<string[]>([]);

  useEffect(() => {
    if (me.kind !== "user") return;
    listItems({ status: "deleted" }).then((r) => (r.ok ? setItems(r.data.items) : setError(r.message)));
  }, [me.kind]);

  async function restore(item: Item) {
    const r = await restoreItem(item.id);
    if (!r.ok) return setError(r.message);
    setItems((xs) => (xs ?? []).filter((x) => x.id !== item.id));
    setRestored((xs) => [...xs, item.name]);
  }

  return (
    <main className={`${styles.main} ${styles.narrow}`}>
      <Link href="/closet" className={styles.headLink}>
        ← 옷장
      </Link>
      <h1 className={screen.title}>삭제한 옷</h1>
      <p className={screen.lead}>삭제하고 30일이 지나면 사진까지 완전히 지워져요.</p>
      {me.kind === "error" && (
        <p role="alert" className={screen.error}>
          {me.message}
        </p>
      )}
      {error && (
        <p role="alert" className={screen.error}>
          {error}
        </p>
      )}
      {restored.length > 0 && (
        <p className={styles.notice} role="status">
          {restored.join(", ")}을(를) 옷장에 되돌렸어요.
        </p>
      )}
      {items === null && me.kind !== "error" && !error && <div className={screen.card} aria-busy="true" />}
      {items && items.length === 0 && <p className={screen.muted}>삭제한 옷이 없어요.</p>}
      {items && items.length > 0 && (
        <ul className={screen.list}>
          {items.map((it) => (
            <li key={it.id} className={styles.row}>
              <span className={styles.rowThumb} style={{ background: COLOR_HEX[it.color_primary] }}>
                {/* eslint-disable-next-line @next/next/no-img-element -- 서명 URL이라 next/image 최적화를 쓰지 않는다 */}
                <img src={it.image.thumb_url} alt="" loading="lazy" />
              </span>
              <span className={styles.rowText}>
                <strong>{it.name}</strong>
                <span className={screen.muted}>{until(it.restorable_until)}까지 복구 가능</span>
              </span>
              <button type="button" className={styles.rowButton} onClick={() => void restore(it)} aria-label={`${it.name} 복구`}>
                복구
              </button>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
