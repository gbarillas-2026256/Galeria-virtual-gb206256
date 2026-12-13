import { useState } from 'react'
import { site } from '../data/mockData'
import T from '../components/T'
import { useI18n } from '../context/I18nContext'

const field = 'w-full border border-nerv/40 bg-carbon px-3 py-2 text-white focus:border-nerv focus:outline-none'

export default function Contact() {
  const { t } = useI18n()
  const [form, setForm] = useState({ name: '', email: '', message: '' })
  const upd = (k) => (e) => setForm((p) => ({ ...p, [k]: e.target.value }))

  const submit = (e) => {
    e.preventDefault()
    const body = `${form.message}\n\n${form.name} <${form.email}>`
    window.location.href = `mailto:${site.email}?subject=${encodeURIComponent('Contacto Galería')}&body=${encodeURIComponent(body)}`
  }

  const wa = `https://wa.me/${site.whatsapp}?text=${encodeURIComponent('Hola, vi la Galería Virtual…')}`

  return (
    <section className="mx-auto max-w-3xl px-4 py-10">
      <T k="contact.title" as="h1" className="title-rex block text-3xl text-white md:text-4xl" />
      <form onSubmit={submit} className="hud mt-6 space-y-4 p-6">
        <label className="block text-xs uppercase tracking-widest"><T k="contact.name" />
          <input required value={form.name} onChange={upd('name')} className={`${field} mt-1`} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="contact.email" />
          <input required type="email" value={form.email} onChange={upd('email')} className={`${field} mt-1`} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="contact.message" />
          <textarea required rows={5} value={form.message} onChange={upd('message')} className={`${field} mt-1`} />
        </label>
        <button type="submit" className="btn btn-solid"><T k="contact.send" /></button>
        <T k="contact.note" as="p" className="text-xs text-silver/60" />
      </form>

      <div className="mt-6 flex flex-wrap items-center gap-4">
        <a href={wa} target="_blank" rel="noreferrer" className="btn"><T k="contact.whatsapp" /></a>
        <span className="text-xs uppercase tracking-widest text-silver/60"><T k="contact.follow" />:</span>
        <a href={site.instagram} target="_blank" rel="noreferrer" aria-label={t('contact.follow') + ' Instagram'} className="underline hover:text-nerv">Instagram</a>
        <a href={site.facebook} target="_blank" rel="noreferrer" aria-label={t('contact.follow') + ' Facebook'} className="underline hover:text-nerv">Facebook</a>
      </div>
    </section>
  )
}
