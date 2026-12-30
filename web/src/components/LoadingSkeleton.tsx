export function LoadingSkeleton() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading market risk monitor"
      className="space-y-6"
    >
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1.06fr_0.94fr]">
        <div className="paper-sheet space-y-4 rounded-lg p-6">
          <div className="skeleton-bar h-5 w-40 rounded" />
          <div className="skeleton-bar h-10 w-52 rounded" />
          <div className="grid grid-cols-2 gap-3">
            <div className="skeleton-bar h-24 rounded-md" />
            <div className="skeleton-bar h-24 rounded-md" />
          </div>
          <div className="skeleton-bar h-10 w-full rounded" />
        </div>
        <div className="paper-sheet space-y-4 rounded-lg p-6">
          <div className="skeleton-bar h-5 w-40 rounded" />
          <div className="skeleton-bar h-10 w-44 rounded" />
          <div className="grid grid-cols-2 gap-3">
            <div className="skeleton-bar h-24 rounded-md" />
            <div className="skeleton-bar h-24 rounded-md" />
          </div>
          <div className="skeleton-bar h-10 w-full rounded" />
        </div>
      </div>

      <div className="paper-sheet space-y-4 rounded-lg p-6">
        <div className="skeleton-bar h-6 w-64 rounded" />
        <div className="skeleton-bar h-[280px] w-full rounded-md" />
      </div>
    </div>
  );
}
