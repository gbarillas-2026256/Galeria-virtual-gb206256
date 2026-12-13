const art = (a, b, label) => {
  const grid = Array.from({ length: 12 }, (_, i) => `<path d="M0 ${i * 65}H600M${i * 55} 0V750"/>`).join('')
  const s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 750"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs><rect width="600" height="750" fill="url(#g)"/><g stroke="rgba(255,255,255,.12)">${grid}</g><circle cx="300" cy="340" r="120" fill="none" stroke="rgba(255,255,255,.55)" stroke-width="3"/><path d="M300 220l104 60v120l-104 60-104-60V280z" fill="none" stroke="rgba(255,255,255,.8)" stroke-width="4"/><text x="300" y="640" fill="#fff" font-family="monospace" font-size="40" text-anchor="middle">${label}</text></svg>`
  return `data:image/svg+xml;utf8,${encodeURIComponent(s)}`
}

const avatar = (a, b, initials) => {
  const s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs><rect width="200" height="200" fill="url(#g)"/><text x="100" y="125" fill="#fff" font-family="monospace" font-size="72" text-anchor="middle">${initials}</text></svg>`
  return `data:image/svg+xml;utf8,${encodeURIComponent(s)}`
}

export const site = {
  whatsapp: '50200000000', // cambia por tu número (502 + 8 dígitos)
  email: 'hola@tugaleria.com.gt',
  instagram: 'https://instagram.com/',
  facebook: 'https://facebook.com/',
}

export const types = {
  fuego: { color: '#F97316' },
  agua: { color: '#38BDF8' },
  electrico: { color: '#FACC15' },
  planta: { color: '#4ADE80' },
  acero: { color: '#94A3B8' },
  espectro: { color: '#A78BFA' },
}

export const artists = [
  {
    id: 'nadia-ixchel',
    name: 'Nadia Ixchel',
    avatar: avatar('#EF4036', '#3b0a08', 'NI'),
    location: { es: 'Ciudad de Guatemala', en: 'Guatemala City' },
    bio: {
      es: 'Ilustradora y pintora autodidacta. Mezcla óleo clásico con estética mecha y paisajes guatemaltecos.',
      en: 'Self-taught illustrator and painter. Blends classic oil with mecha aesthetics and Guatemalan landscapes.',
    },
    instagram: 'https://instagram.com/nadia.ixchel',
    socials: [{ label: 'Instagram', url: 'https://instagram.com/nadia.ixchel' }, { label: 'ArtStation', url: 'https://artstation.com/' }],
  },
  {
    id: 'marco-tzul',
    name: 'Marco Tzul',
    avatar: avatar('#7B3FE4', '#1a0b3b', 'MT'),
    location: { es: 'Quetzaltenango', en: 'Quetzaltenango' },
    bio: {
      es: 'Dibujante de grafito y tinta, y artista digital. Fanart otaku, ángeles caídos y robots gigantes.',
      en: 'Graphite and ink draftsman and digital artist. Otaku fanart, fallen angels and giant robots.',
    },
    instagram: 'https://instagram.com/marco.tzul',
    socials: [{ label: 'Instagram', url: 'https://instagram.com/marco.tzul' }, { label: 'Behance', url: 'https://behance.net/' }],
  },
]

const raw = [
  {
    id: 'unidad-neon', artistId: 'nadia-ixchel', type: 'electrico', year: 2025, size: '3000 × 4000 px',
    title: { es: 'Unidad en Neón', en: 'Unit in Neon' },
    technique: { es: 'Digital (Procreate)', en: 'Digital (Procreate)' },
    origin: { es: 'Fanart · Neon Genesis Evangelion', en: 'Fanart · Neon Genesis Evangelion' },
    references: ['Neon Genesis Evangelion', 'Cyberpunk neon photography'],
    credits: { es: 'Personaje original © Gainax / Khara. Ilustración: Nadia Ixchel.', en: 'Original character © Gainax / Khara. Illustration: Nadia Ixchel.' },
    description: { es: 'Mecha púrpura bajo lluvia de neón, pintado en capas de brillo.', en: 'Purple mecha under neon rain, painted in glow layers.' },
    instagram: 'https://instagram.com/p/EJEMPLO1', image: art('#7B3FE4', '#0B0B0D', 'UNIT-N'),
  },
  {
    id: 'hangar-rojo', artistId: 'nadia-ixchel', type: 'fuego', year: 2023, size: '60 × 80 cm',
    title: { es: 'Hangar de Luz Roja', en: 'Red Light Hangar' },
    technique: { es: 'Óleo sobre lienzo', en: 'Oil on canvas' },
    origin: { es: 'Obra original · Guatemala', en: 'Original work · Guatemala' },
    references: ['Hangares industriales', 'Chiaroscuro'],
    credits: { es: 'Pintura: Nadia Ixchel.', en: 'Painting: Nadia Ixchel.' },
    description: { es: 'Un hangar vacío iluminado por una sola luz de emergencia roja.', en: 'An empty hangar lit by a single red emergency light.' },
    instagram: 'https://instagram.com/p/EJEMPLO2', image: art('#EF4036', '#2a0605', 'HANGAR'),
  },
  {
    id: 'piloto-lcl', artistId: 'nadia-ixchel', type: 'agua', year: 2024, size: '40 × 50 cm',
    title: { es: 'Piloto en el LCL', en: 'Pilot in the LCL' },
    technique: { es: 'Acrílico sobre madera', en: 'Acrylic on wood' },
    origin: { es: 'Fanart · Evangelion', en: 'Fanart · Evangelion' },
    references: ['Neon Genesis Evangelion', 'Fotografía subacuática'],
    credits: { es: 'Pintura: Nadia Ixchel.', en: 'Painting: Nadia Ixchel.' },
    description: { es: 'Retrato sumergido con reflejos naranja y azul.', en: 'Submerged portrait with orange and blue reflections.' },
    instagram: '', image: art('#38BDF8', '#0c2a3d', 'LCL'),
  },
  {
    id: 'volcan-amanecer', artistId: 'nadia-ixchel', type: 'planta', year: 2022, size: '30 × 40 cm',
    title: { es: 'Volcán de Fuego al Amanecer', en: 'Volcán de Fuego at Dawn' },
    technique: { es: 'Acuarela', en: 'Watercolor' },
    origin: { es: 'Antigua Guatemala, Guatemala', en: 'Antigua Guatemala, Guatemala' },
    references: ['Fotografía propia', 'Estudios de nubes'],
    credits: { es: 'Acuarela: Nadia Ixchel.', en: 'Watercolor: Nadia Ixchel.' },
    description: { es: 'Estudio del volcán con tonos verdes y rosados.', en: 'Volcano study in green and pink tones.' },
    instagram: 'https://instagram.com/p/EJEMPLO3', image: art('#4ADE80', '#0f3d22', 'VOLCAN'),
  },
  {
    id: 'angel-cayendo', artistId: 'marco-tzul', type: 'acero', year: 2024, size: 'A3 (29.7 × 42 cm)',
    title: { es: 'Ángel Cayendo', en: 'Falling Angel' },
    technique: { es: 'Grafito sobre papel', en: 'Graphite on paper' },
    origin: { es: 'Obra original · Quetzaltenango', en: 'Original work · Quetzaltenango' },
    references: ['Anatomía clásica', 'Arte gótico'],
    credits: { es: 'Dibujo: Marco Tzul.', en: 'Drawing: Marco Tzul.' },
    description: { es: 'Figura alada en caída libre, sombreado a lápiz 6B.', en: 'Winged figure in free fall, shaded with 6B pencil.' },
    instagram: 'https://instagram.com/p/EJEMPLO4', image: art('#94A3B8', '#1e232b', 'ANGEL'),
  },
  {
    id: 'ronin-neon', artistId: 'marco-tzul', type: 'espectro', year: 2023, size: '21 × 30 cm',
    title: { es: 'Ronin de Neón', en: 'Neon Ronin' },
    technique: { es: 'Tinta china y marcador', en: 'India ink and marker' },
    origin: { es: 'Fanart · Samurái / cyberpunk', en: 'Fanart · Samurai / cyberpunk' },
    references: ['Samurai Champloo', 'Ukiyo-e'],
    credits: { es: 'Ilustración: Marco Tzul.', en: 'Illustration: Marco Tzul.' },
    description: { es: 'Samurái errante con toques de marcador fluorescente.', en: 'Wandering samurai with fluorescent marker accents.' },
    instagram: '', image: art('#A78BFA', '#1b1233', 'RONIN'),
  },
  {
    id: 'mecha-quetzal', artistId: 'marco-tzul', type: 'electrico', year: 2025, size: '4000 × 4000 px',
    title: { es: 'Mecha-Quetzal', en: 'Mecha-Quetzal' },
    technique: { es: 'Digital (Krita)', en: 'Digital (Krita)' },
    origin: { es: 'Original · Guatemala', en: 'Original · Guatemala' },
    references: ['Quetzal (ave nacional)', 'Diseño mecha de los 90'],
    credits: { es: 'Arte digital: Marco Tzul.', en: 'Digital art: Marco Tzul.' },
    description: { es: 'El ave nacional rediseñada como un robot gigante.', en: "Guatemala's national bird redesigned as a giant robot." },
    instagram: 'https://instagram.com/p/EJEMPLO5', image: art('#FACC15', '#3a2f05', 'QUETZAL'),
  },
  {
    id: 'sala-magi', artistId: 'marco-tzul', type: 'agua', year: 2022, size: '50 × 70 cm',
    title: { es: 'Sala MAGI', en: 'MAGI Room' },
    technique: { es: 'Acrílico sobre lienzo', en: 'Acrylic on canvas' },
    origin: { es: 'Fanart · Evangelion', en: 'Fanart · Evangelion' },
    references: ['Neon Genesis Evangelion', 'Arquitectura brutalista'],
    credits: { es: 'Pintura: Marco Tzul.', en: 'Painting: Marco Tzul.' },
    description: { es: 'Tres terminales en una sala fría y azulada.', en: 'Three terminals in a cold, bluish room.' },
    instagram: '', image: art('#38BDF8', '#071a2b', 'MAGI'),
  },
]

export const artworks = raw.map((a, i) => ({ ...a, no: i + 1 }))
