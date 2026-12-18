import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react'
import { useI18n } from '../context/I18nContext'

const RED = '#EF4036'
const clamp = (v) => Math.min(1, Math.max(0, v))
const seg = (t, a, b) => clamp((t - a) / (b - a))
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath()
  ctx.moveTo(x + r, y)
  ctx.arcTo(x + w, y, x + w, y + h, r)
  ctx.arcTo(x + w, y + h, x, y + h, r)
  ctx.arcTo(x, y + h, x, y, r)
  ctx.arcTo(x, y, x + w, y, r)
  ctx.closePath()
}

function hexPath(ctx, r) {
  ctx.beginPath()
  for (let i = 0; i < 6; i++) {
    const a = (i * Math.PI) / 3
    const x = Math.cos(a) * r
    const y = Math.sin(a) * r
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)
  }
  ctx.closePath()
}

function cardFace(ctx, cw, ch) {
  const y = -ch / 2
  ctx.save()
  roundRect(ctx, 0, y, cw, ch, 14)
  ctx.fillStyle = '#0B0B0D'; ctx.fill()
  ctx.lineWidth = 3; ctx.strokeStyle = RED; ctx.stroke()
  roundRect(ctx, 10, y + 10, cw - 20, ch - 20, 8)
  ctx.lineWidth = 1; ctx.strokeStyle = 'rgba(239,64,54,.45)'; ctx.stroke()

  ctx.translate(cw / 2, 0)
  ctx.strokeStyle = RED; ctx.lineWidth = 3
  hexPath(ctx, cw * 0.28); ctx.stroke()
  hexPath(ctx, cw * 0.17); ctx.stroke()
  ctx.fillStyle = RED
  ctx.beginPath(); ctx.arc(0, 0, cw * 0.05, 0, Math.PI * 2); ctx.fill()
  ctx.translate(-cw / 2, 0)

  ctx.fillStyle = RED
  ctx.textAlign = 'center'
  ctx.font = `${Math.round(cw * 0.065)}px "Share Tech Mono", monospace`
  ctx.fillText('CHAOS-01', cw / 2, y + 36)
  ctx.fillText('// PORTAL OPEN', cw / 2, y + ch - 26)
  ctx.restore()
}

function drawPortal(ctx, cx, cy, r, time, fancy) {
  if (r <= 1) return
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r)
  g.addColorStop(0, '#000')
  g.addColorStop(0.55, '#2a0605')
  g.addColorStop(0.9, '#8f1d17')
  g.addColorStop(1, RED)
  ctx.fillStyle = g
  ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill()
  if (!fancy) return

  ctx.save()
  ctx.strokeStyle = RED; ctx.lineWidth = 2
  for (let i = 0; i < 4; i++) {
    ctx.globalAlpha = 0.85 - i * 0.15
    ctx.setLineDash([12 + i * 10, 8 + i * 6])
    ctx.lineDashOffset = -time * 0.12 * (i % 2 ? -1 : 1)
    ctx.beginPath(); ctx.arc(cx, cy, r * (0.25 + i * 0.2), 0, Math.PI * 2); ctx.stroke()
  }
  ctx.setLineDash([])
  ctx.translate(cx, cy); ctx.rotate(time * 0.002)
  ctx.globalAlpha = 0.6; ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5
  hexPath(ctx, r * 0.35); ctx.stroke()
  ctx.restore()
}

function frame(ctx, w, h, t, time, mobile, message) {
  ctx.clearRect(0, 0, w, h)
  const cx = w / 2, cy = h / 2
  const maxR = Math.hypot(w, h) / 2 + 30
  const R0 = mobile ? 0 : Math.min(w, h) * 0.2

  const appear = mobile ? 0 : seg(t, 0, 0.2)
  const open = mobile ? 0 : seg(t, 0.2, 0.5)
  const cover = mobile ? seg(t, 0, 0.45) : seg(t, 0.5, 0.78)
  const reveal = mobile ? seg(t, 0.5, 1) : seg(t, 0.8, 1)

  const r = cover > 0 ? R0 + (maxR - R0) * ease(cover) : R0 * ease(open)
  drawPortal(ctx, cx, cy, r, time, !mobile)

  // carta: dos mitades que se abren como puertas
  if (!mobile && cover === 0) {
    const cw = Math.min(w * 0.62, 250), ch = cw * 1.4
    const s = ease(appear)
    const sx = 1 - ease(open)
    ctx.save()
    ctx.translate(cx, cy); ctx.scale(0.3 + 0.7 * s, 0.3 + 0.7 * s); ctx.rotate((1 - s) * -0.35); ctx.translate(-cx, -cy)
    ctx.globalAlpha = s
    ctx.shadowColor = RED; ctx.shadowBlur = 24
    if (sx > 0.01) {
      ctx.save() // mitad izquierda, bisagra en el borde izquierdo
      ctx.translate(cx - cw / 2, cy); ctx.scale(sx, 1)
      ctx.beginPath(); ctx.rect(0, -ch / 2, cw / 2, ch); ctx.clip()
      cardFace(ctx, cw, ch)
      ctx.restore()
      ctx.save() // mitad derecha, bisagra en el borde derecho
      ctx.translate(cx + cw / 2, cy); ctx.scale(sx, 1); ctx.translate(-cw, 0)
      ctx.beginPath(); ctx.rect(cw / 2, -ch / 2, cw / 2, ch); ctx.clip()
      cardFace(ctx, cw, ch)
      ctx.restore()
    }
    ctx.restore()
  }

  // mensaje de espera, visible mientras el portal cubre la pantalla
  if (cover > 0.25 && reveal < 0.4) {
    ctx.save()
    ctx.globalAlpha = Math.min(1, (cover - 0.25) * 3) * (1 - seg(reveal, 0, 0.4))
    ctx.fillStyle = '#fff'
    ctx.textAlign = 'center'
    ctx.font = `${mobile ? 13 : 16}px "Share Tech Mono", monospace`
    ctx.fillText(message, cx, cy + 6)
    ctx.restore()
  }

  // revelado: agujero circular que crece
  if (reveal > 0) {
    const hr = maxR * ease(reveal)
    ctx.save()
    ctx.globalCompositeOperation = 'destination-out'
    ctx.beginPath(); ctx.arc(cx, cy, hr, 0, Math.PI * 2); ctx.fill()
    ctx.restore()
    ctx.save()
    ctx.globalAlpha = 1 - reveal
    ctx.strokeStyle = RED; ctx.lineWidth = 3
    ctx.beginPath(); ctx.arc(cx, cy, hr, 0, Math.PI * 2); ctx.stroke()
    ctx.restore()
  }
}

const BakuganTransition = forwardRef(function BakuganTransition(_, ref) {
  const { t } = useI18n()
  const message = useRef('')
  message.current = t('transition.connecting')
  const canvasRef = useRef(null)
  const running = useRef(false)
  const raf = useRef(0)

  useEffect(() => () => cancelAnimationFrame(raf.current), [])

  useImperativeHandle(ref, () => ({
    play(onMid) {
      const canvas = canvasRef.current
      if (running.current) return // ignora clics durante la animación
      const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      if (!canvas || reduced) { onMid(); return }

      running.current = true
      const mobile = window.matchMedia('(max-width: 768px), (pointer: coarse)').matches
      const dpr = mobile ? 1 : Math.min(window.devicePixelRatio || 1, 2)
      const w = window.innerWidth, h = window.innerHeight
      canvas.width = w * dpr
      canvas.height = h * dpr
      canvas.style.visibility = 'visible'
      const ctx = canvas.getContext('2d')
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

      const D = mobile ? 450 : 1200
      const midAt = mobile ? 0.45 : 0.78
      const start = performance.now()
      let fired = false
      const text = message.current

      const tick = (now) => {
        const e = now - start
        const t = Math.min(1, e / D)
        frame(ctx, w, h, t, e, mobile, text)
        if (!fired && t >= midAt) { fired = true; onMid() }
        if (t < 1) {
          raf.current = requestAnimationFrame(tick)
        } else {
          ctx.clearRect(0, 0, w, h)
          canvas.style.visibility = 'hidden'
          running.current = false
        }
      }
      raf.current = requestAnimationFrame(tick)
    },
  }))

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-[100] h-full w-full"
      style={{ visibility: 'hidden' }}
    />
  )
})

export default BakuganTransition
