import { Link } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'

export default function Footer() {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <div className="grid gap-6 md:grid-cols-3">
          <div>
            <div className="flex items-center gap-2 text-slate-900">
              <ShieldCheck className="h-5 w-5 text-blue-900" aria-hidden="true" />
              <span className="font-semibold">PayRakshak AI</span>
            </div>
            <p className="mt-2 text-sm text-slate-600">
              Decision-support risk checks for suspicious messages, URLs, and payment
              screenshots. Not a bank, payment processor, or fraud guarantee.
            </p>
          </div>

          <div>
            <h2 className="text-sm font-semibold text-slate-900">Available Checkers</h2>
            <ul className="mt-2 space-y-1.5 text-sm text-slate-600">
              <li>
                <Link to="/message" className="hover:text-blue-900 hover:underline">
                  Scam Message Checker
                </Link>
              </li>
              <li>
                <Link to="/url" className="hover:text-blue-900 hover:underline">
                  URL Structural Checker
                </Link>
              </li>
              <li>
                <Link to="/payment-screenshot" className="hover:text-blue-900 hover:underline">
                  Payment Screenshot Inspector
                </Link>
              </li>
              <li>
                <Link to="/safety-guide" className="hover:text-blue-900 hover:underline">
                  Safety Guide &amp; Limitations
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-sm font-semibold text-slate-900">Privacy &amp; Safety Notice</h2>
            <p className="mt-2 text-sm text-slate-600">
              Submitted text, URLs, and screenshots are processed statelessly and not stored by
              default. Never share OTPs, UPI PINs, or passwords anywhere.
            </p>
          </div>
        </div>

        <div className="mt-6 border-t border-slate-200 pt-4 text-xs text-slate-500">
          PayRakshak AI provides heuristic decision support only. Always verify financial
          transactions directly inside your official bank or UPI app.
        </div>
      </div>
    </footer>
  )
}
