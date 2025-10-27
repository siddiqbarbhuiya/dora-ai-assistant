import base64
from dotenv import load_dotenv
from groq import Groq
load_dotenv()

def image_file_to_base64(image_path):
    """Reads an image from disk and returns its base64-encoded string."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def analyze_image_with_query(query: str, image_path: str) -> str:
    """
    Encodes the given image_path as base64, sends together with query to Groq vision API, and returns the result.
    """
    print('image_path', image_path)
    if not query or not image_path:
        return "Error: both 'query' and 'image' fields required."
    img_b64 = image_file_to_base64(image_path)
    model = "meta-llama/llama-4-maverick-17b-128e-instruct"
    client = Groq()
    messages = [{
        "role": "user",
        "content": [
            {"type": "text", "text": query},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
        ]
    }]
    chat_completion = client.chat.completions.create(
        messages=messages,
        model=model
    )
    return chat_completion.choices[0].message.content