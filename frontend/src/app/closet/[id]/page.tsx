import { Suspense } from "react";
import screen from "../../screen.module.css";
import styles from "../closet.module.css";
import ItemDetail from "./item-detail";

// SCR-220 아이템 상세. 주소의 아이템 ID는 요청마다 달라 Suspense 안에서 읽는다.
async function Detail({ params }: { params: PageProps<"/closet/[id]">["params"] }) {
  const { id } = await params;
  return <ItemDetail id={id} />;
}

export default function ItemPage(props: PageProps<"/closet/[id]">) {
  return (
    <Suspense
      fallback={
        <main className={`${styles.main} ${styles.narrow}`}>
          <div className={screen.card} aria-busy="true" />
        </main>
      }
    >
      <Detail params={props.params} />
    </Suspense>
  );
}
