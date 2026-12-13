import { CheckCircle2, Lock, PhoneCall, ShieldAlert, ShieldCheck } from 'lucide-react'
import CheckerCard from '../components/CheckerCard'

export default function SafetyGuide() {
  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <CheckerCard
        title="Safety Guide & System Limitations"
        subtitle="Understand what PayRakshak AI can check, what it cannot confirm, and how to stay safe with digital payments."
        icon={ShieldCheck}
      >
        <div className="space-y-8 text-sm leading-relaxed text-slate-700">
          {/* Can vs Cannot */}
          <section className="grid gap-5 md:grid-cols-2">
            <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-5">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <CheckCircle2 className="h-5 w-5 text-teal-700" aria-hidden="true" />
                What PayRakshak AI Does
              </h2>
              <ul className="mt-3 list-disc space-y-2 pl-5">
                <li>
                  Flags common social-engineering patterns in messages (urgency, credential
                  requests, impersonation cues, payment pressure).
                </li>
                <li>
                  Inspects URL strings strictly offline for structural red flags (IP hosts,{' '}
                  <code className="rounded bg-teal-100 px-1 py-0.5 font-mono text-xs text-slate-900">@</code>{' '}
                  tricks, punycode, shorteners, suspicious subdomains).
                </li>
                <li>
                  Runs OCR on payment screenshots to extract visible text and check for missing
                  references, pending status, or amount mismatches.
                </li>
                <li>
                  Inspects images and sampled video keyframes with an open-licensed ViT ONNX model and
                  face detection to surface probabilistic synthetic or manipulation indicators.
                </li>
              </ul>
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-5">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <ShieldAlert className="h-5 w-5 text-amber-700" aria-hidden="true" />
                What PayRakshak AI Cannot Do
              </h2>
              <ul className="mt-3 list-disc space-y-2 pl-5">
                <li>Cannot confirm whether money has actually arrived in your bank account.</li>
                <li>Cannot guarantee that a message, website, image, or video is authentic or safe.</li>
                <li>Cannot detect every edited screenshot or unfamiliar deepfake technique, and does not analyze audio tracks.</li>
                <li>Does not monitor your SMS, WhatsApp, email, or bank account.</li>
              </ul>
            </div>
          </section>

          {/* Privacy Architecture */}
          <section className="rounded-xl border border-slate-200 bg-slate-50 p-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Lock className="h-5 w-5 text-blue-900" aria-hidden="true" />
              Privacy &amp; Data Handling
            </h2>
            <ul className="mt-3 list-disc space-y-2 pl-5">
              <li>
                <strong>Stateless by default:</strong> PayRakshak AI does not store submitted
                messages, URLs, or screenshots in a database.
              </li>
              <li>
                <strong>No outbound URL fetching:</strong> Submitted URLs are parsed as text only;
                the backend never opens or crawls them.
              </li>
              <li>
                <strong>Temporary upload cleanup:</strong> Payment screenshots are validated for
                actual image content, processed via temporary files, and deleted immediately
                afterward—including on errors.
              </li>
            </ul>
          </section>

          {/* Practical Verification Rules */}
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <PhoneCall className="h-5 w-5 text-blue-900" aria-hidden="true" />
              Practical Safe Verification Steps
            </h2>
            <ol className="mt-3 list-decimal space-y-2 pl-5">
              <li>
                <strong>Never share OTP, UPI PIN, ATM PIN, or CVV:</strong> No legitimate bank,
                RBI official, courier, or support agent needs your PIN or OTP.
              </li>
              <li>
                <strong>You never enter a UPI PIN to receive money:</strong> Entering a PIN or
                scanning a QR code always authorizes an outgoing payment or mandate.
              </li>
              <li>
                <strong>Never rely on a screenshot alone:</strong> Open your official bank or UPI
                app directly and confirm the credited balance and UTR before handing over goods or
                services.
              </li>
              <li>
                <strong>Use official reporting channels if defrauded:</strong> In India, report
                financial cyber fraud promptly on the official National Cyber Crime Reporting Portal
                (<code>cybercrime.gov.in</code>) or by calling helpline <strong>1930</strong>, and
                notify your bank immediately.
              </li>
            </ol>
          </section>
        </div>
      </CheckerCard>
    </div>
  )
}
