import { useGo } from '../context/NavContext'

// Enlace que dispara la transición Bakugan antes de navegar
export default function TLink({ to, children, onClick, ...props }) {
  const go = useGo()
  return (
    <a
      href={to}
      {...props}
      onClick={(e) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return
        e.preventDefault()
        onClick?.(e)
        go(to)
      }}
    >
      {children}
    </a>
  )
}
