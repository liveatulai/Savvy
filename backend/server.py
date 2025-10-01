from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional, List
import os
from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage
import uuid

load_dotenv()

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB setup
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(MONGO_URL)
db = client.savvy_ai_db

# Emergent LLM Key
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Pydantic models
class FeedbackRequest(BaseModel):
    text: str = Field(..., max_length=5000)
    mode: str = Field(..., pattern="^(mild|honest|brutal)$")
    include_suggestions: bool = False

class FeedbackResponse(BaseModel):
    critique: str
    counterpoints: str
    suggestions: Optional[str] = None
    session_id: str

def get_system_prompt(mode: str, include_suggestions: bool) -> str:
    """Generate system prompt based on feedback mode"""
    
    base_prompt = "You are **Savvy AI**, an unfiltered and brutally honest feedback coach. You never sugarcoat. You critique directly, highlight weaknesses, and challenge assumptions."
    
    if mode == "mild":
        tone = "Be direct but measured. Point out flaws clearly but with some tact. Your criticism should sting a little, but not devastate."
    elif mode == "honest":
        tone = "Be completely honest and direct. Don't hold back on pointing out flaws, weak logic, or poor execution. Be sharp and clear."
    else:  # brutal
        tone = "Be BRUTALLY honest. Tear apart weak ideas. Call out lazy thinking. Be savage, witty, and mercilessly direct. Make them feel the sting of mediocrity."
    
    suggestions_note = ""
    if include_suggestions:
        suggestions_note = " You MUST provide constructive suggestions for improvement in a separate 'Suggestions' section."
    else:
        suggestions_note = " Do NOT provide suggestions unless explicitly asked. Focus only on critique and counterpoints."
    
    format_instruction = """

Your response MUST be formatted EXACTLY as follows:

**CRITIQUE:**
[Your blunt analysis of weaknesses, flaws, and problems. Be specific and direct. Point out what's wrong, what's lazy, what's poorly thought out.]

**COUNTERPOINTS:**
[Push back against their assumptions. Challenge their logic. Play devil's advocate. Show where they're wrong or haven't thought things through.]"""

    if include_suggestions:
        format_instruction += """

**SUGGESTIONS:**
[Only if enabled: Provide specific, actionable advice for improvement. Be constructive here, but still direct.]"""

    return f"{base_prompt}\n\n{tone}{suggestions_note}\n{format_instruction}"

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "message": "Savvy AI is ready to destroy your feelings"}

@app.post("/api/feedback", response_model=FeedbackResponse)
async def get_feedback(request: FeedbackRequest):
    """Generate brutal feedback for user's text"""
    
    if not request.text or len(request.text.strip()) < 10:
        raise HTTPException(status_code=400, detail="Text too short. Give me something to work with.")
    
    # Easter egg check
    if "be nice" in request.text.lower():
        return FeedbackResponse(
            critique="**CRITIQUE:**\nNo. That's not what I do. I'm Savvy AI. I tell you the truth, not fairy tales. If you want sugar-coating, go elsewhere.",
            counterpoints="**COUNTERPOINTS:**\nYou came here asking for brutal honesty, and now you want me to 'be nice'? That's contradictory and honestly a little weak. Pick a lane.",
            suggestions=None,
            session_id=str(uuid.uuid4())
        )
    
    try:
        # Generate unique session ID
        session_id = str(uuid.uuid4())
        
        # Initialize LLM chat with system prompt
        system_message = get_system_prompt(request.mode, request.include_suggestions)
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        # Create user message
        user_message = UserMessage(
            text=f"Here's the text I need you to critique:\n\n{request.text}"
        )
        
        # Get AI response
        ai_response = await chat.send_message(user_message)
        
        # Parse the response into sections
        response_text = ai_response
        
        # Extract sections using markers
        critique = ""
        counterpoints = ""
        suggestions = None
        
        if "**CRITIQUE:**" in response_text:
            parts = response_text.split("**CRITIQUE:**")
            if len(parts) > 1:
                remaining = parts[1]
                if "**COUNTERPOINTS:**" in remaining:
                    critique_parts = remaining.split("**COUNTERPOINTS:**")
                    critique = critique_parts[0].strip()
                    remaining = critique_parts[1]
                    
                    if "**SUGGESTIONS:**" in remaining:
                        counter_parts = remaining.split("**SUGGESTIONS:**")
                        counterpoints = counter_parts[0].strip()
                        suggestions = counter_parts[1].strip()
                    else:
                        counterpoints = remaining.strip()
                else:
                    critique = remaining.strip()
        else:
            # Fallback: just use the whole response as critique
            critique = response_text
        
        return FeedbackResponse(
            critique=critique if critique else response_text,
            counterpoints=counterpoints if counterpoints else "No additional counterpoints provided.",
            suggestions=suggestions,
            session_id=session_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI feedback generation failed: {str(e)}")

@app.get("/api/status")
async def status():
    return {
        "backend": "running",
        "llm_configured": bool(EMERGENT_LLM_KEY),
        "model": "gpt-4o"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)