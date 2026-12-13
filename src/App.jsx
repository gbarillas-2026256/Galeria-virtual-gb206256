import { useCallback, useRef } from 'react'
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { NavCtx } from './context/NavContext'
import BakuganTransition from './components/BakuganTransition'
import Navbar from './components/Navbar'
import T from './components/T'
import Home from './pages/Home'
import Gallery from './pages/Gallery'
import ArtistProfile from './pages/ArtistProfile'
import Profile from './pages/Profile'
import Contact from './pages/Contact'

export default function App() {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const fx = useRef(null)

  // Todo cambio de sección pasa por la transición Bakugan
  const go = useCallback(
    (to) => {
      if (to === pathname) return
      fx.current.play(() => {
        navigate(to)
        window.scrollTo(0, 0)
      })
    },
    [navigate, pathname],
  )

  return (
    <NavCtx.Provider value={{ go }}>
      <BakuganTransition ref={fx} />
      <Navbar />
      <main className="min-h-[70vh]">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/galeria" element={<Gallery />} />
          <Route path="/artista/:id?" element={<ArtistProfile />} />
          <Route path="/perfil" element={<Profile />} />
          <Route path="/contacto" element={<Contact />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <footer className="mt-16 border-t border-nerv/30 py-6 text-center text-xs text-silver/60">
        <T k="footer.text" />
      </footer>
    </NavCtx.Provider>
  )
}
