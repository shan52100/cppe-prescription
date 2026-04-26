import type { Prescription } from '../types/prescription'

interface Props {
  prescription: Prescription
  rawText: string
}

export default function PrescriptionResult({ prescription, rawText }: Props) {
  return (
    <div className="w-full max-w-2xl mx-auto space-y-6">
      {/* Header Info */}
      <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6">
        <h3 className="text-lg font-semibold text-gray-800 mb-3">Prescription Details</h3>
        <div className="grid grid-cols-2 gap-4 text-sm">
          {prescription.doctor_name && (
            <div>
              <span className="text-gray-500">Doctor:</span>
              <span className="ml-2 font-medium">{prescription.doctor_name}</span>
            </div>
          )}
          {prescription.patient_name && (
            <div>
              <span className="text-gray-500">Patient:</span>
              <span className="ml-2 font-medium">{prescription.patient_name}</span>
            </div>
          )}
          {prescription.date && (
            <div>
              <span className="text-gray-500">Date:</span>
              <span className="ml-2 font-medium">{prescription.date}</span>
            </div>
          )}
          <div>
            <span className="text-gray-500">Medicines found:</span>
            <span className="ml-2 font-bold text-primary-600">{prescription.medicines.length}</span>
          </div>
        </div>
      </div>

      {/* Medicine Cards */}
      {prescription.medicines.length > 0 ? (
        <div className="space-y-3">
          <h3 className="text-lg font-semibold text-gray-800">Extracted Medicines</h3>
          {prescription.medicines.map((med, idx) => (
            <div key={idx} className="bg-white rounded-xl shadow-sm border border-gray-100 p-5 hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-medical-100 rounded-full flex items-center justify-center text-medical-600 font-bold text-sm">
                    {idx + 1}
                  </div>
                  <div>
                    <h4 className="font-semibold text-gray-800 text-lg">{med.name}</h4>
                    {med.dosage && <p className="text-primary-600 font-medium">{med.dosage}</p>}
                  </div>
                </div>
              </div>
              <div className="mt-3 grid grid-cols-1 sm:grid-cols-3 gap-2 text-sm">
                {med.frequency && (
                  <div className="bg-blue-50 rounded-lg px-3 py-2">
                    <span className="text-blue-600 font-medium">Frequency:</span>
                    <span className="ml-1 text-blue-800">{med.frequency}</span>
                  </div>
                )}
                {med.timing && (
                  <div className="bg-amber-50 rounded-lg px-3 py-2">
                    <span className="text-amber-600 font-medium">Timing:</span>
                    <span className="ml-1 text-amber-800">{med.timing}</span>
                  </div>
                )}
                {med.instructions && (
                  <div className="bg-green-50 rounded-lg px-3 py-2">
                    <span className="text-green-600 font-medium">Instructions:</span>
                    <span className="ml-1 text-green-800">{med.instructions}</span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-5 text-amber-800">
          <p className="font-medium">No medicines could be identified</p>
          <p className="text-sm mt-1">The OCR extracted text but couldn't identify specific medicine names. The raw text is shown below.</p>
        </div>
      )}

      {/* Additional Instructions */}
      {prescription.additional_instructions && (
        <div className="bg-purple-50 border border-purple-200 rounded-xl p-5">
          <h4 className="font-semibold text-purple-800 mb-2">Additional Instructions</h4>
          <p className="text-purple-700 text-sm">{prescription.additional_instructions}</p>
        </div>
      )}

      {/* Raw OCR Text (collapsible) */}
      <details className="bg-gray-50 rounded-xl border border-gray-200">
        <summary className="p-4 cursor-pointer text-sm font-medium text-gray-600 hover:text-gray-800">
          View Raw OCR Text
        </summary>
        <pre className="px-4 pb-4 text-xs text-gray-600 whitespace-pre-wrap font-mono">{rawText}</pre>
      </details>
    </div>
  )
}
