import { motion } from 'framer-motion'
import type { AgentMode } from '../App'

interface Props {
  onStart: () => void
  serverStatus: string
  agentMode: AgentMode
  onModeChange: (mode: AgentMode) => void
}

export default function LandingPage({ onStart, serverStatus, agentMode, onModeChange }: Props) {
  return (
    <div className="min-h-screen bg-[#0a0a0a] text-white overflow-hidden relative">
      {/* Gradient orbs */}
      <div className="absolute top-[-20%] left-[-10%] w-[600px] h-[600px] bg-blue-600/20 rounded-full blur-[120px] animate-pulse-slow" />
      <div className="absolute bottom-[-20%] right-[-10%] w-[500px] h-[500px] bg-purple-600/15 rounded-full blur-[120px] animate-pulse-slow" />
      <div className="absolute top-[40%] right-[20%] w-[300px] h-[300px] bg-emerald-500/10 rounded-full blur-[80px] animate-glow" />

      {/* Grid pattern overlay */}
      <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:64px_64px]" />

      {/* Nav */}
      <nav className="relative z-10 border-b border-white/5">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <span className="font-semibold text-lg tracking-tight">MediVoice</span>
          </div>

          <div className="flex items-center gap-6 text-sm text-zinc-400">
            <span className="hidden sm:inline">Cloud Healthcare Platform</span>
            <div className="flex items-center gap-1.5">
              <div className={`w-2 h-2 rounded-full ${serverStatus === 'connected' ? 'bg-emerald-500' : 'bg-zinc-600 animate-pulse'}`} />
              <span className="text-xs">{serverStatus === 'connected' ? 'Online' : 'Connecting...'}</span>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <main className="relative z-10 max-w-6xl mx-auto px-6 pt-24 pb-32">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, ease: 'easeOut' }}
          className="text-center"
        >
          {/* Badge */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.2 }}
            className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full border border-white/10 bg-white/5 text-sm text-zinc-300 mb-8"
          >
            <span className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse" />
            Powered by AI &mdash; Groq Vision + Cerebras LLM
          </motion.div>

          {/* Headline */}
          <h1 className="text-5xl sm:text-7xl font-bold tracking-tight leading-[1.1] mb-6">
            <span className="bg-gradient-to-r from-white via-white to-zinc-400 bg-clip-text text-transparent">
              Your Prescription,
            </span>
            <br />
            <span className="bg-gradient-to-r from-blue-400 via-purple-400 to-emerald-400 bg-clip-text text-transparent">
              Understood Instantly
            </span>
          </h1>

          {/* Subtitle */}
          <p className="text-lg sm:text-xl text-zinc-400 max-w-2xl mx-auto mb-12 leading-relaxed">
            Upload a prescription image, our AI extracts every medicine detail,
            and a video assistant walks you through dosage, timing, and instructions — all by voice.
          </p>

          {/* Agent mode toggle */}
          <div className="flex items-center justify-center gap-3 mb-8">
            <span className="text-sm text-zinc-500">Agent Mode:</span>
            <div className="flex bg-white/5 border border-white/10 rounded-xl p-1">
              <button
                onClick={() => onModeChange('cartesia')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  agentMode === 'cartesia'
                    ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                    : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                <span className="flex items-center gap-2">
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  </svg>
                  Voice Only
                </span>
              </button>
              <button
                onClick={() => onModeChange('anam')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  agentMode === 'anam'
                    ? 'bg-purple-500/20 text-purple-400 border border-purple-500/30'
                    : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                <span className="flex items-center gap-2">
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                  Video Avatar
                </span>
              </button>
            </div>
          </div>

          {/* CTA Buttons */}
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
            <motion.button
              whileHover={{ scale: 1.03 }}
              whileTap={{ scale: 0.97 }}
              onClick={onStart}
              className="relative group px-8 py-4 bg-white text-black font-semibold rounded-xl text-lg transition-all hover:shadow-[0_0_40px_rgba(255,255,255,0.15)]"
            >
              <span className="relative z-10 flex items-center gap-2">
                Start Consultation
                <svg className="w-5 h-5 group-hover:translate-x-1 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13 7l5 5m0 0l-5 5m5-5H6" />
                </svg>
              </span>
            </motion.button>
            <span className="text-sm text-zinc-500">
              {agentMode === 'anam' ? 'Anam Video Avatar + Cerebras' : 'Cartesia Voice + Cerebras'}
            </span>
          </div>
        </motion.div>

        {/* Feature Cards */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5, duration: 0.8 }}
          className="grid grid-cols-1 sm:grid-cols-3 gap-4 max-w-4xl mx-auto"
        >
          {[
            {
              title: 'OCR Extraction',
              desc: 'Groq Vision AI reads handwritten & printed prescriptions with 90%+ accuracy',
              icon: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2',
              gradient: 'from-blue-500/20 to-blue-600/5',
              border: 'border-blue-500/20',
            },
            {
              title: 'Video Agent',
              desc: 'An AI avatar converses with you about your medicines, dosage & timing',
              icon: 'M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z',
              gradient: 'from-purple-500/20 to-purple-600/5',
              border: 'border-purple-500/20',
            },
            {
              title: 'Cloud Storage',
              desc: 'Encrypted AWS S3 + DynamoDB — your data is secure and always accessible',
              icon: 'M3 15a4 4 0 004 4h9a5 5 0 10-.1-9.999 5.002 5.002 0 10-9.78 2.096A4.001 4.001 0 003 15z',
              gradient: 'from-emerald-500/20 to-emerald-600/5',
              border: 'border-emerald-500/20',
            },
          ].map((f, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.6 + i * 0.15 }}
              className={`bg-gradient-to-b ${f.gradient} rounded-2xl p-6 border ${f.border} backdrop-blur-sm`}
            >
              <div className="w-10 h-10 bg-white/10 rounded-lg flex items-center justify-center mb-4">
                <svg className="w-5 h-5 text-white/80" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d={f.icon} />
                </svg>
              </div>
              <h4 className="font-semibold text-white mb-2">{f.title}</h4>
              <p className="text-sm text-zinc-400 leading-relaxed">{f.desc}</p>
            </motion.div>
          ))}
        </motion.div>

        {/* Tech stack pills */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1.2 }}
          className="flex flex-wrap justify-center gap-3 mt-16"
        >
          {['React', 'FastAPI', 'Groq Vision', 'Cerebras', 'LiveKit', 'Anam Avatar', 'AWS S3', 'DynamoDB', 'Lambda'].map((tech) => (
            <span key={tech} className="px-3 py-1 text-xs text-zinc-500 border border-white/5 rounded-full bg-white/[0.02]">
              {tech}
            </span>
          ))}
        </motion.div>
      </main>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/5 py-6 text-center text-xs text-zinc-600">
        Cloud Healthcare Document Voice Assistant &mdash; Tejaswini Baskar &amp; Shanmugapriyan M
      </footer>
    </div>
  )
}
