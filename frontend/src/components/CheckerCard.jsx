export default function CheckerCard({ title, subtitle, icon: Icon, children }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
      <header className="mb-6 border-b border-slate-100 pb-5">
        <div className="flex items-start gap-3">
          {Icon && (
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-blue-900">
              <Icon className="h-6 w-6" aria-hidden="true" />
            </div>
          )}
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              {title}
            </h1>
            {subtitle && (
              <p className="mt-1.5 text-base text-slate-600">{subtitle}</p>
            )}
          </div>
        </div>
      </header>
      {children}
    </section>
  )
}
