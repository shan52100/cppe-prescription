import axios from 'axios'
import type { UploadResponse, VoiceQueryResponse, Prescription } from '../types/prescription'

const API_BASE = '/api'

const api = axios.create({ baseURL: API_BASE })

export async function uploadPrescription(file: File): Promise<UploadResponse> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post('/prescriptions/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function getPrescription(id: string): Promise<Prescription> {
  const { data } = await api.get(`/prescriptions/${id}`)
  return data.prescription
}

export async function getAllPrescriptions(): Promise<Prescription[]> {
  const { data } = await api.get('/prescriptions/')
  return data.prescriptions
}

export async function sendVoiceQuery(text: string, prescriptionId: string): Promise<VoiceQueryResponse> {
  const { data } = await api.post('/voice/query', { text, prescription_id: prescriptionId })
  return data
}

export async function sendAgentChat(
  text: string,
  prescriptionId: string,
  chatHistory: { role: string; content: string }[]
): Promise<{ success: boolean; answer: string }> {
  const { data } = await api.post('/voice/agent-chat', {
    text,
    prescription_id: prescriptionId,
    chat_history: chatHistory,
  })
  return data
}

export async function getSampleQueries(): Promise<string[]> {
  const { data } = await api.get('/voice/sample-queries')
  return data.queries
}

export async function healthCheck(): Promise<{ status: string; ocr_mode: string; storage: string }> {
  const { data } = await api.get('/health')
  return data
}
