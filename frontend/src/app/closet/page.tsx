import { Suspense } from "react";
import screen from "../screen.module.css";
import ClosetView from "./closet-view";
import styles from "./closet.module.css";

// SCR-200 옷장. 주소의 ?deleted= 안내를 읽는 부분이 있어 Suspense 안에서 그린다.
export default function ClosetPage() {
  return (
    <Suspense
      fallback={
        <main className={styles.main}>
          <div className={screen.card} aria-busy="true" />
        </main>
      }
    >
      <ClosetView />
    </Suspense>
  );
}
