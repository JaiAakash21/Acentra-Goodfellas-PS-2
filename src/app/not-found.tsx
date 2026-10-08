import Link from 'next/link';

export default function NotFound() {
  return (
    <div className="min-h-screen bg-slate-900 text-white flex flex-col items-center justify-center p-6 text-center">
      <div className="w-16 h-16 rounded-2xl bg-cyan-500/20 text-cyan-400 flex items-center justify-center font-bold text-2xl mb-4 border border-cyan-500/30">
        404
      </div>
      <h2 className="text-2xl font-bold mb-2">Page Not Found</h2>
      <p className="text-slate-400 text-sm max-w-md mb-6">
        The page you are looking for does not exist. Please return to the Patient Care Plan Dashboard.
      </p>
      <Link
        href="/patient"
        className="bg-[#00d8f6] text-slate-950 font-bold px-6 py-3 rounded-xl hover:bg-cyan-400 transition-colors text-sm"
      >
        Go to Patient Dashboard
      </Link>
    </div>
  );
}
