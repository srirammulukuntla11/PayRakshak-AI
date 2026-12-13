import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import Footer from './components/Footer'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import MediaChecker from './pages/MediaChecker'
import MessageChecker from './pages/MessageChecker'
import PaymentScreenshotChecker from './pages/PaymentScreenshotChecker'
import SafetyGuide from './pages/SafetyGuide'
import UrlChecker from './pages/UrlChecker'

function NotFoundPage() {
  return (
    <div className="mx-auto max-w-xl rounded-xl border border-slate-200 bg-white p-8 text-center">
      <h1 className="text-2xl font-bold text-slate-900">Page not found</h1>
      <p className="mt-2 text-sm text-slate-600">
        The page you requested does not exist. Use the navigation bar or return to the home page.
      </p>
      <Link
        to="/"
        className="mt-5 inline-flex items-center rounded-lg bg-blue-900 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800"
      >
        Return Home
      </Link>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-blue-900 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
        >
          Skip to main content
        </a>
        <Navbar />
        <main id="main-content" className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/message" element={<MessageChecker />} />
            <Route path="/url" element={<UrlChecker />} />
            <Route path="/payment-screenshot" element={<PaymentScreenshotChecker />} />
            <Route path="/media" element={<MediaChecker />} />
            <Route path="/safety-guide" element={<SafetyGuide />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </BrowserRouter>
  )
}
