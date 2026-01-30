import uvicorn
import os
from groq import Groq
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Load environment variables
load_dotenv()

# ==========================================
# 🔑 API Config
# ==========================================
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    print("❌ ERROR: GROQ_API_KEY not found in .env file")

# Configure Groq
client = Groq(api_key=GROQ_API_KEY)

app = FastAPI()

# Allow Frontend to talk to Backend (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class CodeRequest(BaseModel):
    code: str
    language: str

@app.get("/")
def read_root():
    return FileResponse("index.html")

@app.post("/analyze")
async def analyze_code(request: CodeRequest):
    print(f"📥 Received code for analysis in {request.language}...")

    # 1. Static Analysis (Basic Rule Checks)
    static_issues = []
    if not request.code.strip():
        return {"error": "Code is empty"}
    
    if len(request.code.split('\n')) > 100:
        static_issues.append("⚠️ Code is very long. Consider splitting it.")
    if "print" in request.code and request.language == "Python":
        static_issues.append("ℹ️ Usage of 'print()' detected. Use logging instead.")

    # 2. AI Analysis (Gemini)
    try:
        # Prompt Engineering
        prompt = (
            f"Act as a Senior Developer. Review this {request.language} code.\n"
            "1. Rewrite the code to be cleaner and more efficient.\n"
            "2. Then, on a new line, type exactly '|||'.\n"
            "3. Then, list the improvements made.\n"
            f"\nCode:\n{request.code}"
        )

        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a Senior Developer. Return only the requested format."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1024,
            top_p=1,
            stream=False,
            stop=None,
        )
        
        # Check if AI refused to answer (safety filters)
        if not completion.choices:
            return {
                "refactored_code": "# AI Error",
                "explanation": "The AI blocked this request (Safety Filter). Try different code.",
                "issues": static_issues
            }

        content = completion.choices[0].message.content

        # Split Code and Explanation
        if "|||" in content:
            refactored_code, explanation = content.split("|||", 1)
        else:
            refactored_code = content
            explanation = "Optimization complete."

        # Clean Markdown
        refactored_code = refactored_code.strip()
        if refactored_code.startswith("```"):
            refactored_code = refactored_code.split("\n", 1)[1]  # Remove first line (```python)
            if refactored_code.endswith("```"):
                refactored_code = refactored_code[:-3]  # Remove last line (```)
        
        refactored_code = refactored_code.strip()

        print("✅ Analysis Successful!")
        return {
            "refactored_code": refactored_code.strip(),
            "explanation": explanation.strip(),
            "issues": static_issues
        }

    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        # RETURN THE ERROR TO THE FRONTEND
        return {
            "refactored_code": f"❌ Error: {str(e)}",
            "explanation": "Please check your API Key in main.py and restart the server.",
            "issues": ["Backend Error Detected"]
        }

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)