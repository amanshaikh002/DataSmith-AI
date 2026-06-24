const NAV = [
  { icon: "✦", label: "Home", active: true },
  { icon: "✎", label: "Edit" },
  { icon: "⌕", label: "Search" },
  { icon: "◫", label: "Docs" },
  { icon: "⊞", label: "Apps" },
];

export function Sidebar() {
  return (
    <aside className="flex flex-col items-center gap-1 w-14 py-4 bg-base border-r border-border/40 z-10 flex-shrink-0">
      {/* Logo */}
      <div className="mb-4 w-8 h-8 rounded-xl bg-purple-mid/20 border border-purple-mid/30 flex items-center justify-center">
        <span className="text-purple-light text-base font-bold">✦</span>
      </div>

      <div className="flex-1 flex flex-col gap-1">
        {NAV.slice(1).map((n) => (
          <button
            key={n.label}
            title={n.label}
            className="w-10 h-10 rounded-xl flex items-center justify-center text-muted hover:text-purple-light hover:bg-purple-glow/10 transition-all duration-150 text-base"
          >
            {n.icon}
          </button>
        ))}
      </div>

      {/* Bottom settings */}
      <div className="flex flex-col gap-1 mt-auto">
        <button className="w-10 h-10 rounded-xl flex items-center justify-center text-muted hover:text-purple-light hover:bg-purple-glow/10 transition-all duration-150 text-sm">
          ⚙
        </button>
        <div className="w-8 h-8 rounded-full bg-purple-mid flex items-center justify-center text-white text-xs font-semibold mx-auto">
          U
        </div>
      </div>
    </aside>
  );
}
