import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Home from './pages/Home'
import ComingSoon from './pages/ComingSoon'
import Lookbook from './pages/Lookbook'
import MixMatch from './pages/MixMatch'
import TryOn from './pages/TryOn'
import TryOnResult from './pages/TryOnResult'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="lookbook" element={<Lookbook />} />
        <Route path="mix" element={<MixMatch />} />
        <Route path="try-on" element={<TryOn />} />
        <Route path="try-on/:jobId" element={<TryOnResult />} />
        <Route path="saved" element={<ComingSoon title="Saved looks" phase={6} />} />
        <Route path="*" element={<ComingSoon title="Page not found" />} />
      </Route>
    </Routes>
  )
}
