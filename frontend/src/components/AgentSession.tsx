import { useState, useRef, useEffect, useCallback, useMemo } from 'react'
import {
  LiveKitRoom,
  VideoTrack,
  useVoiceAssistant,
  BarVisualizer,
  RoomAudioRenderer,
  useConnectionState,
  useRoomContext,
} from '@livekit/components-react'
import { Room, ConnectionState, Track } from 'livekit-client'
import { motion, AnimatePresence } from 'framer-motion'
import { uploadPrescription } from '../services/api'
import type { Prescription, UploadResponse } from '../types/prescription'

import type { AgentMode } from '../App'

interface Props {
  agentMode: AgentMode
  onDisconnect: () => void
}

interface ConnectionDetails {
  serverUrl: string
  roomName: string
  participantToken: string
}

export default function AgentSession({ agentMode, onDisconnect }: Props) {
  const [connectionDetails, setConnectionDetails] = useState<ConnectionDetails | null>(null)
  const [isConnecting, setIsConnecting] = useState(true)
  const room = useMemo(() => new Room(), [])

  useEffect(() => {
    async function connect() {
      try {
        const res = await fetch('/api/livekit/connection-details', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ agent_mode: agentMode }),
        })
        const data = await res.json()
        setConnectionDetails(data)
      } catch (e) {
        console.error('Failed to get connection details:', e)
      } finally {
        setIsConnecting(false)
      }
    }
    connect()
  }, [])

  if (isConnecting) {
    return (
      <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-center"
        >
          <div className="w-16 h-16 mx-auto border-4 border-zinc-800 border-t-blue-500 rounded-full animate-spin mb-6" />
          <p className="text-zinc-400 text-lg">Connecting to your prescription assistant...</p>
          <p className="text-zinc-600 text-sm mt-2">Setting up video agent</p>
        </motion.div>
      </div>
    )
  }

  if (!connectionDetails) {
    return (
      <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-400 mb-4">Failed to connect to the agent</p>
          <button onClick={onDisconnect} className="px-6 py-2 bg-zinc-800 text-white rounded-lg hover:bg-zinc-700">
            Go Back
          </button>
        </div>
      </div>
    )
  }

  return (
    <LiveKitRoom
      room={room}
      token={connectionDetails.participantToken}
      serverUrl={connectionDetails.serverUrl}
      audio={true}
      connectOptions={{ autoSubscribe: true }}
      onDisconnected={onDisconnect}
      className="min-h-screen bg-[#0a0a0a]"
    >
      <RoomAudioRenderer />
      <SessionContent onDisconnect={onDisconnect} />
    </LiveKitRoom>
  )
}

function SessionContent({ onDisconnect }: { onDisconnect: () => void }) {
  const { state: agentState, audioTrack, videoTrack } = useVoiceAssistant()
  const connectionState = useConnectionState()
  const room = useRoomContext()
  const [prescription, setPrescription] = useState<Prescription | null>(null)
  const [rawText, setRawText] = useState('')
  const [isUploading, setIsUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [chatMessages, setChatMessages] = useState<{ role: string; text: string }[]>([])
  const [textInput, setTextInput] = useState('')
  const [micEnabled, setMicEnabled] = useState(true)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chatMessages])

  const handleUpload = useCallback(async (file: File) => {
    setUploadError(null)
    setIsUploading(true)
    try {
      const data: UploadResponse = await uploadPrescription(file)
      setPrescription(data.prescription)
      setRawText(data.raw_text)
      setChatMessages(prev => [...prev, {
        role: 'system',
        text: `Prescription uploaded! Found ${data.medicine_count} medicine(s). The avatar can now help you understand your prescription.`
      }])

      // Send prescription data to the agent via LiveKit data channel
      try {
        const payload = JSON.stringify({
          type: 'prescription_data',
          prescription: data.prescription,
          raw_text: data.raw_text,
        })
        room.localParticipant.publishData(
          new TextEncoder().encode(payload),
          { reliable: true }
        )
        console.log('Sent prescription data to agent')
      } catch (e) {
        console.warn('Failed to send prescription to agent:', e)
      }
    } catch (err: any) {
      setUploadError(err.response?.data?.detail || 'Upload failed')
    } finally {
      setIsUploading(false)
    }
  }, [room])

  const isAvatar = videoTrack !== undefined
  const isAgentConnected = agentState !== 'disconnected' && agentState !== 'connecting'

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-white">
      {/* Top bar */}
      <div className="border-b border-white/5 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <span className="font-semibold text-sm">MediVoice</span>
          <span className="text-xs text-zinc-500 hidden sm:inline">Prescription Consultation</span>
        </div>

        <div className="flex items-center gap-4">
          {/* Agent status */}
          <div className="flex items-center gap-2 text-xs">
            <div className={`w-2 h-2 rounded-full ${
              isAgentConnected ? 'bg-emerald-500' :
              agentState === 'connecting' ? 'bg-amber-500 animate-pulse' :
              'bg-zinc-600'
            }`} />
            <span className="text-zinc-400">
              {agentState === 'listening' ? 'Listening...' :
               agentState === 'thinking' ? 'Thinking...' :
               agentState === 'speaking' ? 'Speaking...' :
               agentState === 'connecting' ? 'Agent joining...' :
               connectionState === ConnectionState.Connected ? 'Connected' : 'Connecting...'}
            </span>
          </div>

          <button
            onClick={onDisconnect}
            className="px-4 py-1.5 text-sm bg-red-500/10 text-red-400 border border-red-500/20 rounded-lg hover:bg-red-500/20 transition-colors"
          >
            End Session
          </button>
        </div>
      </div>

      {/* Main layout: Left (Upload + Medicines) | Right (Avatar + Chat) */}
      <div className="flex h-[calc(100vh-57px)]">

        {/* LEFT PANEL — Upload & Prescription Data */}
        <div className="w-[420px] border-r border-white/5 flex flex-col overflow-hidden">
          {/* Upload section */}
          <div className="p-5 border-b border-white/5">
            <h3 className="text-sm font-semibold text-zinc-300 mb-3 flex items-center gap-2">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              Upload Prescription
            </h3>
            <div
              className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all
                ${isUploading ? 'border-blue-500/30 bg-blue-500/5' : 'border-white/10 hover:border-white/20 hover:bg-white/[0.02]'}`}
              onClick={() => fileInputRef.current?.click()}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg,image/webp,application/pdf"
                className="hidden"
                onChange={e => { const f = e.target.files?.[0]; if (f) handleUpload(f) }}
              />
              {isUploading ? (
                <div className="flex items-center justify-center gap-3">
                  <div className="w-5 h-5 border-2 border-blue-400/30 border-t-blue-400 rounded-full animate-spin" />
                  <span className="text-sm text-blue-400">Processing with Groq Vision...</span>
                </div>
              ) : (
                <>
                  <svg className="w-8 h-8 mx-auto text-zinc-600 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
                  </svg>
                  <p className="text-sm text-zinc-400">Drop prescription image or click</p>
                  <p className="text-xs text-zinc-600 mt-1">PNG, JPG, WebP, PDF</p>
                </>
              )}
            </div>
            {uploadError && (
              <p className="text-red-400 text-xs mt-2">{uploadError}</p>
            )}
          </div>

          {/* Prescription data */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {prescription ? (
              <AnimatePresence>
                <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                  {/* Patient info */}
                  <div className="bg-white/[0.03] rounded-xl p-4 border border-white/5 mb-4">
                    <div className="grid grid-cols-2 gap-3 text-xs">
                      {prescription.patient_name && (
                        <div>
                          <span className="text-zinc-500">Patient</span>
                          <p className="text-zinc-200 font-medium mt-0.5">{prescription.patient_name}</p>
                        </div>
                      )}
                      {prescription.doctor_name && (
                        <div>
                          <span className="text-zinc-500">Doctor</span>
                          <p className="text-zinc-200 font-medium mt-0.5">{prescription.doctor_name}</p>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Medicines */}
                  <h4 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-3">
                    Medicines ({prescription.medicines.length})
                  </h4>
                  <div className="space-y-2">
                    {prescription.medicines.map((med, idx) => (
                      <motion.div
                        key={idx}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: idx * 0.1 }}
                        className="bg-white/[0.03] rounded-lg p-3 border border-white/5"
                      >
                        <div className="flex items-center gap-2">
                          <div className="w-6 h-6 bg-blue-500/20 rounded-full flex items-center justify-center text-blue-400 text-xs font-bold">
                            {idx + 1}
                          </div>
                          <span className="font-medium text-sm text-zinc-200">{med.name}</span>
                          {med.dosage && <span className="text-xs text-blue-400 bg-blue-500/10 px-2 py-0.5 rounded-full">{med.dosage}</span>}
                        </div>
                        <div className="flex gap-2 mt-2 ml-8 flex-wrap">
                          {med.frequency && <span className="text-xs text-zinc-500 bg-white/5 px-2 py-0.5 rounded">{med.frequency}</span>}
                          {med.timing && <span className="text-xs text-amber-400/80 bg-amber-500/10 px-2 py-0.5 rounded">{med.timing}</span>}
                          {med.instructions && <span className="text-xs text-emerald-400/80 bg-emerald-500/10 px-2 py-0.5 rounded">{med.instructions}</span>}
                        </div>
                      </motion.div>
                    ))}
                  </div>

                  {/* Raw text toggle */}
                  {rawText && (
                    <details className="mt-4">
                      <summary className="text-xs text-zinc-600 cursor-pointer hover:text-zinc-400">Raw OCR Text</summary>
                      <pre className="mt-2 text-xs text-zinc-600 whitespace-pre-wrap font-mono bg-white/[0.02] p-3 rounded-lg border border-white/5">{rawText}</pre>
                    </details>
                  )}
                </motion.div>
              </AnimatePresence>
            ) : (
              <div className="text-center py-12">
                <div className="w-16 h-16 mx-auto bg-white/5 rounded-full flex items-center justify-center mb-4">
                  <svg className="w-8 h-8 text-zinc-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <p className="text-zinc-500 text-sm">No prescription uploaded yet</p>
                <p className="text-zinc-700 text-xs mt-1">Upload an image above to get started</p>
              </div>
            )}
          </div>
        </div>

        {/* RIGHT PANEL — Avatar + Chat */}
        <div className="flex-1 flex flex-col">
          {/* Avatar / Audio visualizer area */}
          <div className="flex-1 relative flex items-center justify-center bg-gradient-to-b from-[#0a0a0a] to-[#111]">
            {/* Background glow */}
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              <div className="w-64 h-64 bg-purple-500/10 rounded-full blur-[80px]" />
            </div>

            {isAvatar && videoTrack ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="relative z-10 rounded-2xl overflow-hidden shadow-2xl shadow-black/50 border border-white/5"
                style={{ width: '480px', height: '360px' }}
              >
                <VideoTrack
                  trackRef={videoTrack}
                  className="w-full h-full object-cover"
                />
              </motion.div>
            ) : (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="relative z-10 text-center"
              >
                {/* Audio visualizer for non-avatar agent */}
                {audioTrack ? (
                  <div className="flex flex-col items-center gap-6">
                    <div className="w-32 h-32 bg-gradient-to-br from-blue-500/20 to-purple-500/20 rounded-full flex items-center justify-center border border-white/10">
                      <BarVisualizer
                        state={agentState}
                        trackRef={audioTrack}
                        barCount={5}
                        className="h-16"
                        options={{ minHeight: 10 }}
                      />
                    </div>
                    <p className="text-sm text-zinc-400">
                      {agentState === 'speaking' ? 'Medi is speaking...' :
                       agentState === 'listening' ? 'Listening to you...' :
                       agentState === 'thinking' ? 'Thinking...' :
                       'Waiting for agent...'}
                    </p>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-4">
                    <div className="w-24 h-24 bg-white/5 rounded-full flex items-center justify-center border border-white/10">
                      <div className="w-8 h-8 border-3 border-zinc-700 border-t-blue-500 rounded-full animate-spin" />
                    </div>
                    <p className="text-sm text-zinc-500">Waiting for avatar agent to join...</p>
                    <p className="text-xs text-zinc-700">Make sure the agent is running</p>
                  </div>
                )}
              </motion.div>
            )}

            {/* Agent state badge */}
            {isAgentConnected && (
              <div className="absolute top-4 left-4 z-20 flex items-center gap-2 bg-black/60 backdrop-blur-sm rounded-full px-3 py-1.5 border border-white/10">
                <div className={`w-2 h-2 rounded-full ${
                  agentState === 'speaking' ? 'bg-blue-500 animate-pulse' :
                  agentState === 'listening' ? 'bg-emerald-500 animate-pulse' :
                  agentState === 'thinking' ? 'bg-amber-500 animate-pulse' :
                  'bg-zinc-500'
                }`} />
                <span className="text-xs text-zinc-300 capitalize">{agentState || 'idle'}</span>
              </div>
            )}
          </div>

          {/* Bottom controls */}
          <div className="border-t border-white/5 px-6 py-4 flex items-center justify-between bg-[#0a0a0a]">
            <div className="flex items-center gap-3 text-xs text-zinc-500">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
              <span>Speak to the avatar or upload a prescription on the left</span>
            </div>

            {/* Mic toggle */}
            <div className="flex items-center gap-4">
              <button
                onClick={async () => {
                  const newState = !micEnabled
                  setMicEnabled(newState)
                  await room.localParticipant.setMicrophoneEnabled(newState)
                }}
                className={`relative flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-all ${
                  micEnabled
                    ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/25'
                    : 'bg-red-500/15 text-red-400 border border-red-500/30 hover:bg-red-500/25'
                }`}
              >
                {micEnabled && (
                  <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-emerald-500 rounded-full animate-pulse" />
                )}
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  {micEnabled ? (
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  ) : (
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z M17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
                  )}
                </svg>
                {micEnabled ? 'Mic On' : 'Mic Off'}
              </button>

              <div className="flex items-center gap-2 text-xs text-zinc-600">
                <span>Deepgram STT</span>
                <span className="text-zinc-700">|</span>
                <span>Cerebras LLM</span>
                <span className="text-zinc-700">|</span>
                <span>Anam Avatar</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
