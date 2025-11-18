import os
import requests
from dotenv import load_dotenv

load_dotenv()
HUGGINGFACE_API_KEY = os.getenv('HF_API_TOKEN')

API_URL = "https://api-inference.huggingface.co/models/iarfmoose/t5-base-question-generator"

headers = {
    "Authorization": f"Bearer {HUGGINGFACE_API_KEY}",
    "Content-Type": "application/json"
}

prompt = "My day was stressful because I had too many meetings and urgent deadlines."

payload = {
    "inputs": prompt,
    "parameters": {
        "max_new_tokens": 64,
        "temperature": 0.7,
        "return_full_text": False
    }
}

def test_question_generation():
    try:
        print("🔍 Sending request to Hugging Face Inference API...")
        response = requests.post(API_URL, headers=headers, json=payload)

        print(f"📡 Status code: {response.status_code}")
        if response.status_code == 200:
            output = response.json()
            print("✅ Output received:")
            print(output)

            if isinstance(output, list) and "generated_text" in output[0]:
                questions = output[0]["generated_text"].split('\n')
                print("\n💬 Generated Questions:")
                for i, q in enumerate(questions, 1):
                    print(f"{i}. {q}")
            else:
                print("⚠️ Unexpected format or missing 'generated_text'.")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")

    except Exception as e:
        print(f"🚨 Exception occurred: {e}")

if __name__ == "__main__":
    test_question_generation()
