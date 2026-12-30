export function LoadingSkeleton() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading market risk monitor"
      className="space-y-6"
    >
      <div
        className="grid grid-cols-1 gap-6 border-b pb-5 sm:grid-cols-2"
        style={{ borderColor: 'var(--line)' }}
      >
        <div className="space-y-2.5">
          <div className="skeleton-bar h-4 w-32" />
          <div className="skeleton-bar h-9 w-48" />
          <div className="skeleton-bar h-4 w-64" />
        </div>
        <div className="space-y-2.5">
          <div className="skeleton-bar h-4 w-32" />
          <div className="skeleton-bar h-9 w-48" />
          <div className="skeleton-bar h-4 w-64" />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_336px]">
        <div className="space-y-3">
          <div className="skeleton-bar h-6 w-72" />
          <div className="skeleton-bar h-[380px] w-full" />
        </div>
        <div className="space-y-4">
          <div className="skeleton-bar h-20 w-full" />
          <div className="skeleton-bar h-40 w-full" />
          <div className="skeleton-bar h-28 w-full" />
        </div>
      </div>
    </div>
  );
}
