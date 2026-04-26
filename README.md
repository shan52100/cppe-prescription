# Prescription Voice Assistant

**Cloud Healthcare Document Voice Assistant** — Upload medical prescriptions, extract medicine data via OCR, and query using voice commands.

Built by **Tejaswini Baskar & Shanmugapriyan M** for Cloud Computing coursework.

## Architecture

```
User uploads prescription image
        │
        ▼
   React Frontend (Vite + TypeScript)
        │
        ▼
   FastAPI Backend (Python)
        │
        ├──► OCR Engine (Tesseract local / AWS Textract)
        │         │
        │         ▼
        │    Prescription Parser (extract medicines, dosage, frequency)
        │         │
        │         ▼
        ├──► S3 (image storage, encrypted) ──► Lambda (OCR trigger)
        │
        ├──► DynamoDB (structured prescription data)
        │
        └──► Voice Query Engine
                  │
                  ▼
            Spoken Response (Browser Speech API)
```

## AWS Services Used (All Free Tier)

| Service | Usage | Free Tier Limit |
|---------|-------|-----------------|
| **Amazon S3** | Prescription image storage (AES-256 encrypted) | 5GB, 20K GET/mo |
| **AWS Lambda** | OCR processing triggered by S3 upload | 1M requests/mo |
| **Amazon Textract** | Text extraction from prescription images | 1000 pages/mo |
| **Amazon DynamoDB** | Extracted prescription data storage | 25GB, 25 RCU/WCU |
| **Amazon API Gateway** | REST API endpoint management | 1M calls/mo |
| **Amazon CloudWatch** | System monitoring & logging | 5GB ingestion |

## Quick Start

### Option A: Local Mode (No AWS needed — works immediately)

```bash
# 1. Backend
cd backend
pip install -r requirements.txt
python -m src.main

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev

# 3. Open http://localhost:5173
```

Local mode uses **Tesseract OCR** (install it first):
- **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki → add to PATH
- **Mac**: `brew install tesseract`
- **Linux**: `sudo apt install tesseract-ocr`

### Option B: Full AWS Deployment

```bash
# 1. Ensure AWS CLI is configured
aws configure
# Enter: Access Key, Secret Key, Region (us-east-1), Output format (json)

# 2. Deploy AWS resources (S3, DynamoDB, Lambda, API Gateway)
bash aws/setup.sh

# 3. Start backend (now uses AWS Textract + S3 + DynamoDB)
cd backend
pip install -r requirements.txt
python -m src.main

# 4. Start frontend
cd frontend
npm install
npm run dev
```

### Teardown AWS Resources
```bash
bash aws/teardown.sh
```

## Features

1. **Prescription Upload** — Drag-and-drop or file picker (PNG, JPG, WebP, PDF)
2. **OCR Extraction** — Automatic text extraction from prescription images
3. **Medicine Parsing** — Identifies medicine names, dosage, frequency, timing, instructions
4. **Voice Queries** — Ask questions using your microphone:
   - "What medicines should I take?"
   - "What should I take in the morning?"
   - "What is the dosage of Paracetamol?"
   - "How often should I take my medicines?"
5. **Text-to-Speech Responses** — System speaks the answers back
6. **Prescription History** — View all past uploaded prescriptions
7. **Cloud Storage** — Encrypted storage in S3 + DynamoDB

## User Flow

```
Upload Prescription Image → OCR Processing → Extract Medicine Data
                                                      │
Voice Query → Speech-to-Text (Browser API) ──────────►│
                                                      ▼
                                              Query Engine
                                                      │
                                                      ▼
                                              Text-to-Speech
                                                      │
                                                      ▼
                                              Voice Response
```

## Example Interaction

1. User uploads a prescription image
2. System extracts: **Paracetamol 500mg** (twice daily, after meals), **Amoxicillin 250mg** (once daily)
3. User asks: *"What medicines should I take today?"*
4. System responds: *"Your prescription has 2 medicines. Paracetamol 500mg, twice daily, after meals. Amoxicillin 250mg, once daily."*

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| OCR | Tesseract (local) / AWS Textract (cloud) |
| Voice | Web Speech API (STT + TTS) |
| Storage | AWS S3, DynamoDB (cloud) / Local JSON (dev) |
| Infra | AWS CloudFormation, Lambda, API Gateway, CloudWatch |

## Project Structure

```
prescription-voice-assistant/
├── frontend/                    # React + Vite + TypeScript
│   ├── src/
│   │   ├── App.tsx             # Main app with upload → result → voice flow
│   │   ├── components/
│   │   │   ├── PrescriptionUpload.tsx   # Image upload (drag & drop)
│   │   │   ├── PrescriptionResult.tsx   # Display extracted medicines
│   │   │   └── VoiceAssistant.tsx       # Voice interaction UI
│   │   ├── services/api.ts     # Backend API calls
│   │   └── types/prescription.ts
│   └── package.json
├── backend/                     # FastAPI Python backend
│   ├── src/
│   │   ├── main.py             # FastAPI server
│   │   ├── routes/
│   │   │   ├── prescription.py # Upload + OCR endpoints
│   │   │   └── voice.py        # Voice query endpoints
│   │   ├── services/
│   │   │   ├── ocr_service.py          # Tesseract / Textract
│   │   │   ├── prescription_parser.py  # Text → structured JSON
│   │   │   ├── query_engine.py         # Answer voice queries
│   │   │   └── storage_service.py      # S3 + DynamoDB / local
│   │   ├── models/prescription.py      # Data models
│   │   └── config/aws.py              # AWS configuration
│   ├── requirements.txt
│   └── Dockerfile
├── aws/                         # Infrastructure as Code
│   ├── template.yaml           # CloudFormation (all Free Tier)
│   ├── setup.sh                # One-command AWS deployment
│   └── teardown.sh             # Cleanup script
└── README.md
```

## Security

- **HTTPS encryption** for all API requests
- **Server-side encryption (AES-256)** for S3 stored files
- **IAM least-privilege roles** for Lambda execution
- **Input validation** — only PNG/JPG/WebP/PDF accepted, 10MB max
- **Public access blocked** on S3 bucket
- **CloudWatch monitoring** for suspicious activity

## Scalability

- **AWS Lambda** automatically scales for concurrent OCR requests
- **API Gateway** handles thousands of requests
- **S3** provides unlimited prescription storage
- **DynamoDB on-demand** auto-scales for large datasets
- **Event-driven**: S3 upload → Lambda trigger → automatic processing

## Authors

- **Tejaswini Baskar** — Engineering Lead, QA
- **Shanmugapriyan M** — Cloud Architect, QA
