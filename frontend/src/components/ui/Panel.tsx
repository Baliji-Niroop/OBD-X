import { useId, type ReactNode } from 'react'

export function Panel({
  title,
  eyebrow,
  description,
  action,
  icon,
  children,
  className = '',
}: {
  title: string
  eyebrow?: string
  description?: string
  action?: ReactNode
  icon?: ReactNode
  children: ReactNode
  className?: string
}) {
  const titleId = `panel-${useId()}`

  return (
    <section className={`panel ${className}`} aria-labelledby={titleId}>
      <header className="panel__header">
        {icon}
        <div className="panel__heading">
          {eyebrow && <p className="eyebrow">{eyebrow}</p>}
          <h2 id={titleId}>{title}</h2>
          {description && <p className="panel__description">{description}</p>}
        </div>
        {action && <div className="panel__action">{action}</div>}
      </header>
      <div className="panel__body">{children}</div>
    </section>
  )
}
