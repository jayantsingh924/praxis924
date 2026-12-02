import logging
import urllib.request
import json
from google import genai
from google.genai import types
from app.core.config import settings

logger = logging.getLogger("Praxis924.Gemini")

class GeminiService:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.hf_token = settings.HF_TOKEN
        
        if self.hf_token:
            logger.info("Using Hugging Face Inference API for LLM operations.")
            self.model_name = "Qwen/Qwen2.5-72B-Instruct"
            self.client = None
        elif self.api_key:
            self.client = genai.Client(api_key=self.api_key)
            self.model_name = "gemini-1.5-flash"
        else:
            logger.warning("Neither GEMINI_API_KEY nor HF_TOKEN configured. Service will operate in development fallback mode.")
            self.client = None

    def _query_huggingface(self, messages: list) -> str:
        url = f"https://api-inference.huggingface.co/models/{self.model_name}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.hf_token}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 2048
        }
        
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                return res_data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"Hugging Face Inference API error: {e}")
            return f"AI failed to respond via Hugging Face. (Error: {e})"

    def chat_response(self, system_prompt: str, user_message: str, history_messages: list) -> str:
        """Sends chat threads and role configurations to LLM and retrieves textual replies."""
        if self.hf_token:
            messages = [{"role": "system", "content": system_prompt}]
            for msg in history_messages:
                role = "user" if msg["sender"] == "user" else "assistant"
                messages.append({"role": role, "content": msg["content"]})
            messages.append({"role": "user", "content": user_message})
            return self._query_huggingface(messages)

        if not self.client:
            return f"Simulated AI response for role guidance. You said: '{user_message}'"
            
        try:
            # Build conversation contents list
            contents = []
            for msg in history_messages:
                role = "user" if msg["sender"] == "user" else "model"
                contents.append(
                    types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=msg["content"])]
                    )
                )
            # Add latest message
            contents.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=user_message)]
                )
            )
            
            # Configure request parameters
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7
            )
            
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config
            )
            return response.text
        except Exception as e:
            logger.error(f"GenAI Client error: {str(e)}")
            return f"AI failed to respond due to a service error. (Details: {str(e)})"

    def generate_roadmap(self, role: str, experience: str, skills: str) -> str:
        """Generates a structured learning roadmap in JSON format using configured LLM."""
        system_prompt = (
            "You are an expert technical curriculum designer. "
            "Generate a highly-tailored 4-week learning roadmap for a developer preparing for technical interviews.\n"
            "Format the output strictly as a JSON array of Weeks. Do not include markdown code block formatting (like ```json ... ```). "
            "Just return the raw JSON string.\n"
            "The JSON structure must match this schema:\n"
            "[\n"
            "  {\n"
            "    \"id\": \"week-1\",\n"
            "    \"title\": \"Week 01: Week Title\",\n"
            "    \"subtitle\": \"Focus Area Subtitle\",\n"
            "    \"status\": \"active\",\n"
            "    \"tasks\": [\n"
            "      {\n"
            "        \"id\": \"w1-t1\",\n"
            "        \"title\": \"Task Title\",\n"
            "        \"type\": \"Theory | Algorithm | Coding | Patterns\",\n"
            "        \"status\": \"pending\",\n"
            "        \"tag\": \"Optional short tag\"\n"
            "      }\n"
            "    ]\n"
            "  }\n"
            "]\n"
            "Make sure the first week status is 'active' and subsequent weeks are 'locked'. All tasks status should start as 'pending'.\n"
            "Customize the weeks and tasks based on: "
            f"Target Role: {role}, Experience Level: {experience}, Skills: {skills}."
        )

        if self.hf_token:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "Create the roadmap."}
            ]
            return self._query_huggingface(messages)

        if not self.client:
            return ""

        try:
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                response_mime_type="application/json"
            )
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=["Create the roadmap."],
                config=config
            )
            return response.text
        except Exception as e:
            logger.error(f"Gemini roadmap generation error: {str(e)}")
            return ""

gemini_service = GeminiService()
