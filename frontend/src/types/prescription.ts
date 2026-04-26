export interface Medicine {
  name: string
  dosage: string
  frequency: string
  instructions: string
  timing: string
}

export interface Prescription {
  prescription_id: string
  patient_name: string
  doctor_name: string
  date: string
  raw_text: string
  medicines: Medicine[]
  additional_instructions: string
  image_url: string
  created_at: string
}

export interface UploadResponse {
  success: boolean
  prescription_id: string
  raw_text: string
  prescription: Prescription
  medicine_count: number
}

export interface VoiceQueryResponse {
  success: boolean
  query: string
  answer: string
  medicines_referenced: string[]
}
