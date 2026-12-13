import { createContext, useContext } from 'react'

export const NavCtx = createContext({ go: () => {} })
export const useGo = () => useContext(NavCtx).go
