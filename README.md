# Krishna AWS Backend

This backend connects the ESP32-S3 firmware to AWS:

```text
ESP32-S3 WAV -> EC2 FastAPI -> S3 -> Amazon Transcribe -> Amazon Bedrock -> Amazon Polly -> WAV -> ESP32-S3
```

## AWS Services Used

- `Amazon S3` stores temporary audio and transcript files.
- `Amazon Transcribe` performs speech-to-text.
- `Amazon Bedrock` generates the Krishna-style answer.
- `Amazon Polly` converts the answer into speech.

## Backend Contract For ESP32

Endpoint:

```text
POST /chat/audio
```

Request:

- body: `audio/wav`
- preferred format: `16 kHz`, `16-bit`, `mono`, PCM WAV

Response:

- body: `audio/wav`
- format: `16 kHz`, `16-bit`, `mono`, PCM WAV

This matches the firmware in:

```text
../krishna-esp32
```

## Local Setup

Create a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create `.env` from `.env.example` and fill in:

```text
AWS_REGION=ap-south-1
KRISHNA_S3_BUCKET=your-krishna-audio-bucket
BEDROCK_MODEL_ID=amazon.nova-lite-v1:0
POLLY_VOICE_ID=Kajal
```

Run:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Health check:

```text
http://localhost:8000/health
```

## EC2 Setup

For the full EC2 deployment runbook, see:

```text
EC2_DEPLOYMENT.md
```

On EC2, run the same app behind port `8000` first.

Your ESP32 firmware backend URL should be:

```text
http://YOUR_EC2_PUBLIC_IP:8000/chat/audio
```

For production, put it behind HTTPS using Nginx or an AWS load balancer.

## Required AWS Permissions

Attach an IAM role to EC2 with access to:

- S3 bucket used by `KRISHNA_S3_BUCKET`
- Amazon Transcribe
- Amazon Bedrock runtime invoke
- Amazon Polly synthesize speech

Minimum policy shape:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "transcribe:StartTranscriptionJob",
        "transcribe:GetTranscriptionJob",
        "transcribe:DeleteTranscriptionJob"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "polly:SynthesizeSpeech"
      ],
      "Resource": "*"
    }
  ]
}
```

Tighten `Resource` values later after the prototype is stable.

## Bedrock Model

Default:

```text
amazon.nova-lite-v1:0
```

You must enable the model in Amazon Bedrock for your AWS account and region.

The code uses Bedrock `Converse`, so you can swap to another supported chat model by changing:

```text
BEDROCK_MODEL_ID
```

## Polly Voice

Default:

```text
POLLY_VOICE_ID=Kajal
POLLY_ENGINE=neural
POLLY_LANGUAGE_CODE=en-IN
```

If your region or voice does not support `neural`, change:

```text
POLLY_ENGINE=standard
```

Useful Indian voice starting points:

- `Kajal`
- `Raveena`
- `Aditi`

## First Test Without ESP32

Use any short WAV file:

```bash
curl -X POST ^
  -H "Content-Type: audio/wav" ^
  --data-binary "@sample.wav" ^
  http://localhost:8000/chat/audio ^
  --output response.wav
```

Then play `response.wav`.

## Product Behavior

The backend prompt keeps Krishna respectful:

- inspired by Krishna's teachings
- does not claim to be the literal deity Krishna
- uses Bhagavad Gita context only when retrieved
- keeps responses short enough for voice playback

The first version includes a small local Gita context file in:

```text
app/data/gita_verses.json
```

Replace this later with a fuller reviewed knowledge base.
