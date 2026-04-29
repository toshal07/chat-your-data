import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def ask_openai(question, context):

    prompt = f"""
    You are an AI assistant helping users analyze documents.

    Use ONLY the provided context to answer the question.
    If the answer is not in the context, say:
    "The answer is not available in the provided document."

    Context:
    {context}

    Question:
    {question}

    Answer:
    """

    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You answer based strictly on provided context."},
            {"role": "user", "content": prompt}
        ]
    )

    return response.choices[0].message.content

