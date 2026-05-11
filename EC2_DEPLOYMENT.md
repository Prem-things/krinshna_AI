# Run Krishna Backend On AWS EC2

This guide runs the Krishna backend on an EC2 instance.

Final flow:

```text
ESP32-S3 -> EC2 FastAPI -> S3 -> Transcribe -> Bedrock -> Polly -> EC2 -> ESP32-S3
```

## 1. AWS Resources Needed

Create or confirm these first:

- EC2 instance
- IAM role attached to EC2
- S3 bucket for temporary audio
- Bedrock model access enabled
- Security group allowing your backend port

Recommended AWS region for India:

```text
ap-south-1
```

Use the same region for:

- EC2
- S3 bucket
- Transcribe
- Bedrock
- Polly

## 2. Create S3 Bucket

Create a bucket such as:

```text
krishna-audio-yourname
```

Keep it private.

The backend only needs temporary object access.

## 3. Enable Bedrock Model Access

In AWS Console:

```text
Amazon Bedrock -> Model access
```

Enable the model you want to use.

The backend default is:

```text
amazon.nova-lite-v1:0
```

If that model is not available in your selected region, pick a Bedrock chat model that supports the Converse API and put that model ID in `.env`.

## 4. Create EC2 IAM Role

Create an IAM role for EC2 and attach it to your instance.

The role needs permissions for:

- S3 temporary audio files
- Amazon Transcribe
- Amazon Bedrock runtime
- Amazon Polly

Example policy:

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

Replace:

```text
YOUR_BUCKET_NAME
```

with your real S3 bucket name.

## 5. Create EC2 Instance

Recommended for first prototype:

```text
Ubuntu Server 24.04 LTS
t3.micro or t3.small
20 GB storage
```

Security group inbound rules:

| Type | Port | Source |
| --- | ---: | --- |
| SSH | 22 | Your IP |
| Custom TCP | 8000 | Your IP first, then device/network as needed |

For a quick prototype, port `8000` is enough.

For production, use HTTPS on `443`.

## 6. Upload Project To EC2

From your laptop, upload the `krishna-backend` folder.

Example with `scp`:

```bash
scp -i your-key.pem -r "C:\Users\DELL\Desktop\krishna ai\krishna-backend" ubuntu@YOUR_EC2_PUBLIC_IP:/home/ubuntu/
```

Then SSH into EC2:

```bash
ssh -i your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```

## 7. Install And Run Backend

On EC2:

```bash
sudo mkdir -p /opt/krishna-backend
sudo rsync -a /home/ubuntu/krishna-backend/ /opt/krishna-backend/
sudo chown -R ubuntu:ubuntu /opt/krishna-backend
cd /opt/krishna-backend
chmod +x deploy/ec2_setup.sh
./deploy/ec2_setup.sh
```

Create environment file:

```bash
cp .env.example .env
nano .env
```

Set values:

```text
AWS_REGION=ap-south-1
KRISHNA_S3_BUCKET=YOUR_BUCKET_NAME
BEDROCK_MODEL_ID=amazon.nova-lite-v1:0
POLLY_VOICE_ID=Kajal
POLLY_ENGINE=neural
POLLY_LANGUAGE_CODE=en-IN
```

Run manually first:

```bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Check from browser:

```text
http://YOUR_EC2_PUBLIC_IP:8000/health
```

Expected response:

```json
{
  "ok": true,
  "region": "ap-south-1",
  "bedrock_model_id": "amazon.nova-lite-v1:0",
  "polly_voice_id": "Kajal"
}
```

## 8. Run As A Service

After manual run works, stop it with:

```text
Ctrl+C
```

Install the systemd service:

```bash
sudo cp deploy/systemd/krishna-backend.service /etc/systemd/system/krishna-backend.service
sudo systemctl daemon-reload
sudo systemctl enable krishna-backend
sudo systemctl start krishna-backend
```

Check status:

```bash
sudo systemctl status krishna-backend
```

View logs:

```bash
journalctl -u krishna-backend -f
```

## 9. Test With WAV File

From EC2 or your laptop:

```bash
curl -X POST \
  -H "Content-Type: audio/wav" \
  --data-binary "@sample.wav" \
  http://YOUR_EC2_PUBLIC_IP:8000/chat/audio \
  --output response.wav
```

If `response.wav` is created and plays, the cloud pipeline works.

## 10. Connect ESP32-S3

In VS Code ESP-IDF:

```text
ESP-IDF: SDK Configuration Editor
```

Open:

```text
Krishna Voice Assistant
```

Set backend URL:

```text
http://YOUR_EC2_PUBLIC_IP:8000/chat/audio
```

Then build and flash the ESP32-S3 firmware.

## 11. Important Notes

Do not put AWS access keys on the ESP32.

Do not put AWS access keys in firmware.

Best practice:

```text
ESP32 only talks to your EC2 backend.
EC2 calls AWS using its attached IAM role.
```

For production:

- use HTTPS
- restrict security group sources
- add device authentication
- add request size limits
- add logs and monitoring
- use WebSocket or streaming for lower latency

## 12. Common Errors

### Bedrock Access Denied

Fix:

- attach IAM permission `bedrock:InvokeModel`
- enable model access in Bedrock Console
- confirm the model exists in your selected region

### Transcribe Fails

Fix:

- S3 bucket must be in the same region as Transcribe
- IAM role must allow S3 and Transcribe actions
- input must be valid WAV

### Polly Voice Error

Fix:

- change `POLLY_ENGINE=standard`
- try another voice such as `Raveena` or `Aditi`
- confirm voice supports your selected language and engine

### ESP32 Cannot Reach EC2

Fix:

- EC2 security group allows inbound port `8000`
- backend is listening on `0.0.0.0`
- ESP32 has internet access
- backend URL uses the EC2 public IP
