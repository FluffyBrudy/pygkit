import type { ReactNode } from "react";
import Toc, { type TocItem } from "./Toc";

export default function DocPage({
  toc = [],
  children,
}: {
  toc?: TocItem[];
  children: ReactNode;
}) {
  return (
    <div className="xl:grid xl:grid-cols-[minmax(0,48rem)_14rem] xl:gap-10">
      <main className="min-w-0">
        {toc.length > 0 && <Toc items={toc} variant="inline" />}
        {children}
      </main>
      {toc.length > 0 && (
        <aside className="hidden xl:block">
          <Toc items={toc} variant="rail" />
        </aside>
      )}
    </div>
  );
}
