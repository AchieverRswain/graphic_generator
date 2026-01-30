# config.py
import os
from dotenv import load_dotenv
import vertexai
from vertexai.generative_models import GenerativeModel
from vertexai.preview.vision_models import ImageGenerationModel
from google.oauth2 import service_account


def init_vertex():
    load_dotenv()

    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION")
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    credentials = service_account.Credentials.from_service_account_file(
        cred_path
    )

    vertexai.init(
        project=project_id,
        location=location,
        credentials=credentials
    )

    # ✅ ONLY WORKING TEXT MODEL
    text_model = GenerativeModel("gemini-2.0-flash")

    # ✅ WORKING IMAGE MODEL
    image_model = ImageGenerationModel.from_pretrained(
        "imagen-3.0-generate-002"
    )

    return {
        "text": text_model,
        "image": image_model
    }
