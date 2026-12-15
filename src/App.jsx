import { useCallback, useRef } from 'react'
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { RequireAuth, RequireRole } from './components/AuthGuard'
import BakuganTransition from './components/BakuganTransition'
import Navbar from './components/Navbar'
import T from './components/T'
import { NavCtx } from './context/NavContext'
import Admin from './pages/Admin'
import ArtistProfile from './pages/ArtistProfile'
import Contact from './pages/Contact'
import Gallery from './pages/Gallery'
import Home from './pages/Home'
import Login from './pages/Login'
import MyArtworks from './pages/MyArtworks'
import Profile from './pages/Profile'
import Register from './pages/Register'
import Upload from './pages/Upload'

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
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/subir" element={<RequireAuth><Upload /></RequireAuth>} />
          <Route path="/mis-obras" element={<RequireAuth><MyArtworks /></RequireAuth>} />
          <Route path="/admin" element={<RequireRole role="admin"><Admin /></RequireRole>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <footer className="mt-16 border-t border-nerv/30 py-6 text-center text-xs text-silver/60">
        <T k="footer.text" />
      </footer>
    </NavCtx.Provider>
  )
}
