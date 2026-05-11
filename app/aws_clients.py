import boto3

from app.config import Settings


class AwsClients:
    def __init__(self, settings: Settings) -> None:
        self.s3 = boto3.client("s3", region_name=settings.aws_region)
        self.transcribe = boto3.client("transcribe", region_name=settings.aws_region)
        self.bedrock = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        self.polly = boto3.client("polly", region_name=settings.aws_region)
