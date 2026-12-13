import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  FileImage,
  Link2,
  MessageSquareWarning,
  ShieldCheck,
  Video,
} from 'lucide-react'

const CHECKERS = [
  {
    to: '/message',
    title: 'Scam Message Checker',
    description:
      'Paste SMS, WhatsApp, or email text to inspect urgency pressure, credential requests, impersonation cues, and payment lures.',
    cta: 'Check a message',
    Icon: MessageSquareWarning,
    available: true,
  },
  {
    to: '/url',
    title: 'URL Structural Checker',
    description:
      'Inspect a suspicious web link safely offline for IP hosts, punycode lookalikes, user-info tricks, shorteners, and deceptive subdomains.',
    cta: 'Check a URL',
    Icon: Link2,
    available: true,
  },
  {
    to: '/payment-screenshot',
    title: 'Payment Screenshot Inspector',
    description:
      'Extract visible text with OCR to check status wording, UTR references, and amount mismatches against an expected amount.',
    cta: 'Inspect a screenshot',
    Icon: FileImage,
    available: true,
  },
  {
    to: '/media',
    title: 'Media / Deepfake Checker',
    description:
      'Inspect images and videos using an open-licensed ViT ONNX model and face-region sampling for probabilistic synthetic/manipulation indicators.',
    cta: 'Check image or video',
    Icon: Video,
    available: true,
  },
]

const HOW_IT_WORKS = [
  {
    step: '1',
    title: 'Submit suspicious content',
    text: 'Paste a message, enter a web link, or upload a payment screenshot. No account or personal details required.',
  },
  {
    step: '2',
    title: 'Transparent signal checks',
    text: 'PayRakshak AI runs documented text rules, offline URL parsing, or OCR extraction without visiting links or storing submissions.',
  },
  {
    step: '3',
    title: 'Verify before acting',
    text: 'Review the plain-language warning indicators, assessment limitations, and practical next steps before trusting any request.',
  },
]

export default function Home() {
  return (
    <div className="space-y-10">
      {/* Hero Section */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-10">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Explainable Digital Fraud Decision Support
          </div>
          <h1 className="mt-4 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
            Pause and inspect suspicious messages, links, and payment screenshots before you act.
          </h1>
          <p className="mt-4 text-base leading-relaxed text-slate-600 sm:text-lg">
            PayRakshak AI helps everyday digital-payment users, senior citizens, students, and small
            merchants spot common fraud warning signs with clear explanations and practical safety
            guidance.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/message"
              className="inline-flex items-center gap-2 rounded-lg bg-blue-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800"
            >
              Check a Message
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/url"
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
            >
              Check a URL
            </Link>
            <Link
              to="/payment-screenshot"
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
            >
              Inspect Screenshot
            </Link>
            <Link
              to="/media"
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
            >
              Check Media
            </Link>
          </div>
        </div>
      </section>

      {/* Checkers Grid */}
      <section aria-labelledby="checkers-heading">
        <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 id="checkers-heading" className="text-xl font-bold text-slate-900">
              Available Risk Checkers
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Choose the check that matches the suspicious content you received.
            </p>
          </div>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          {CHECKERS.map(({ to, title, description, cta, Icon, available }) => (
            <article
              key={to}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-6 shadow-xs"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-900">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <span
                    className={`rounded-md px-2.5 py-0.5 text-xs font-semibold ${
                      available
                        ? 'bg-teal-50 text-teal-800 border border-teal-200'
                        : 'bg-slate-100 text-slate-700 border border-slate-200'
                    }`}
                  >
                    {available ? 'Available' : 'Coming Soon'}
                  </span>
                </div>
                <h3 className="mt-4 text-lg font-bold text-slate-900">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>
              </div>
              <div className="mt-5 pt-2">
                <Link
                  to={to}
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-900 hover:text-blue-700 hover:underline"
                >
                  {cta}
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section aria-labelledby="how-heading" className="rounded-xl border border-slate-200 bg-white p-6 sm:p-8">
        <h2 id="how-heading" className="text-xl font-bold text-slate-900">
          How PayRakshak AI Works
        </h2>
        <div className="mt-5 grid gap-6 md:grid-cols-3">
          {HOW_IT_WORKS.map((item) => (
            <div key={item.step} className="flex gap-3.5">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-blue-900 text-sm font-bold text-white">
                {item.step}
              </span>
              <div>
                <h3 className="text-sm font-bold text-slate-900">{item.title}</h3>
                <p className="mt-1 text-sm text-slate-600">{item.text}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Prominent Disclaimer */}
      <section
        aria-label="Important safety disclaimer"
        className="rounded-xl border border-amber-300 bg-amber-50 p-5 text-amber-950"
      >
        <div className="flex items-start gap-3">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
          <div className="text-sm">
            <h2 className="font-bold">Important Safety &amp; Verification Disclaimer</h2>
            <p className="mt-1 leading-relaxed">
              PayRakshak AI is a decision-support tool, not a bank, payment processor, or guarantee
              against fraud. A low-risk output does not guarantee that a message, link, or
              screenshot is genuine. Always verify payment receipt in your official bank/UPI app
              and never share OTPs, UPI PINs, or passwords.
            </p>
          </div>
        </div>
      </section>
    </div>
  )
}
