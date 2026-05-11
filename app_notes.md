# Notes

The ESP32 firmware sends raw WAV bytes to `/chat/audio`.

Amazon Transcribe batch transcription requires the media file to be in S3, so the backend uploads each request to the configured bucket, starts a job, polls for completion, then deletes temporary files unless `KRISHNA_KEEP_S3_OBJECTS=true`.

Amazon Polly returns raw PCM when `OutputFormat=pcm`; the backend wraps it into a WAV header because the ESP32 playback code expects WAV.
