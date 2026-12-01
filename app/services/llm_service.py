import json
import httpx
from typing import Dict, Any, List, Optional
from app.config import settings
from app.models import Release

class LLMService:
    """
    Analyzes actual collected release information using Google Gemini (preferred) or OpenAI.
    Adheres strictly to the AI rules:
    - Never hallucinate features or changes.
    - Never infer security issues without evidence.
    - Ground output in original collected content.
    - State 'Insufficient information' when details are not in source.
    """

    def __init__(self):
        self._gemini_key: Optional[str] = None
        self._openai_key: Optional[str] = None

    @property
    def gemini_key(self) -> Optional[str]:
        if self._gemini_key is not None:
            return self._gemini_key.strip() if self._gemini_key else None
        return settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else None

    @gemini_key.setter
    def gemini_key(self, value: Optional[str]):
        self._gemini_key = value

    @property
    def openai_key(self) -> Optional[str]:
        if self._openai_key is not None:
            return self._openai_key.strip() if self._openai_key else None
        return settings.OPENAI_API_KEY.strip() if settings.OPENAI_API_KEY else None

    @openai_key.setter
    def openai_key(self, value: Optional[str]):
        self._openai_key = value

    @property
    def provider(self) -> str:
        return settings.DEFAULT_LLM_PROVIDER.lower()

    @property
    def gemini_model(self) -> str:
        return settings.GEMINI_MODEL

    @property
    def openai_model(self) -> str:
        return settings.OPENAI_MODEL

    @property
    def is_configured(self) -> bool:
        if self.provider == "gemini" and self.gemini_key and len(self.gemini_key) > 5:
            return True
        if self.provider == "openai" and self.openai_key and len(self.openai_key) > 5:
            return True
        return False

    @property
    def provider_name(self) -> str:
        if self.is_configured:
            return f"{self.provider.upper()} ({self.gemini_model if self.provider == 'gemini' else self.openai_model})"
        return "LLM Not Configured"

    async def analyze_release(self, release: Release, team_context: str = "") -> Dict[str, Any]:
        """Analyzes a single real release and extracts verified structured items."""
        if not self.is_configured:
            raise RuntimeError("LLM is not configured. Please set GEMINI_API_KEY or OPENAI_API_KEY to analyze releases.")

        prompt = f"""You are DevUpdate AI, an expert software release analyzer.
Analyze the following ACTUAL release note for {release.software_name} (Version: {release.version}).

STRICT RULES:
1. Ground ALL statements strictly in the provided release content.
2. NEVER hallucinate or assume unmentioned features, fixes, or breaking changes.
3. NEVER infer a security issue without explicit evidence (like CVE or security advisory) in the text.
4. If information for a section is missing or unclear, write "Insufficient information in release notes."
5. Be concise and actionable for developers.

Team Tech Stack / Context:
{team_context or 'Standard development team context.'}

Release Title: {release.title}
Release Date: {release.release_date or 'Not specified'}
Source URL: {release.source_url}

Release Notes Content:
{release.cleaned_content[:8000]}

Respond ONLY with a valid JSON object matching this schema:
{{
  "summary": "2-3 concise sentences summarizing what actually changed.",
  "importance": "High" | "Medium" | "Low",
  "importance_reason": "Specific reason for this rating based strictly on the text.",
  "new_features": ["Feature 1", "Feature 2"],
  "security_updates": ["Security fix 1 if mentioned; otherwise leave empty"],
  "breaking_changes": ["Breaking change 1 if mentioned; otherwise leave empty"],
  "compatibility_concerns": "Any runtime, compiler, or dependency changes mentioned, or 'None mentioned'",
  "developer_impact": "Direct operational or code impact on software developers.",
  "recommended_actions": ["Practical action 1 (e.g. review dependency, test suite)", "Practical action 2"]
}}
"""
        return await self._call_llm(prompt)

    async def generate_digest(self, releases: List[Release], team_context: str = "") -> Dict[str, Any]:
        """Synthesizes an executive digest across actual collected releases."""
        if not self.is_configured:
            raise RuntimeError("LLM is not configured. Please set GEMINI_API_KEY or OPENAI_API_KEY to generate digests.")

        if not releases:
            raise ValueError("No releases provided to generate digest.")

        # Build combined corpus from real releases
        corpus_parts = []
        for r in releases:
            corpus_parts.append(f"""
---
Software: {r.software_name}
Version: {r.version}
Date: {r.release_date or 'Unknown'}
Source: {r.source_url}
Content Snippet:
{r.cleaned_content[:2000]}
---""")
        corpus = "\n".join(corpus_parts)

        prompt = f"""You are DevUpdate AI. Synthesize an Executive Developer Release Digest from the following real releases.

STRICT INSTRUCTIONS:
- Base every single point strictly on the provided releases.
- Mention security updates ONLY if explicitly stated in the source text.
- Highlight actual breaking changes mentioned in the text.
- Provide practical recommendations (testing, dependency checks, reviewing migration guides).
- Never fabricate updates or percentages.

Team Context & Stored Preferences:
{team_context or 'Standard software engineering stack.'}

Releases to Summarize:
{corpus}

Respond ONLY with a valid JSON object matching this schema:
{{
  "title": "Concise Headline for this Digest",
  "executive_summary": "High-level summary of the most important updates across these releases.",
  "important_updates": ["High-priority update 1 and why it matters", "High-priority update 2 and why it matters"],
  "security_updates": ["Security update 1 if any; otherwise empty array"],
  "breaking_changes": ["Breaking change 1 if any; otherwise empty array"],
  "developer_impact": "How these combined changes affect developers and project stability.",
  "recommended_actions": ["Action 1 for the team", "Action 2 for the team"],
  "historical_context": "How these updates relate to the team's stack or previous updates, if relevant"
}}
"""
        return await self._call_llm(prompt)

    async def _call_llm(self, prompt: str) -> Dict[str, Any]:
        if self.provider == "gemini":
            return await self._call_gemini(prompt)
        return await self._call_openai(prompt)

    async def _call_gemini(self, prompt: str) -> Dict[str, Any]:
        import asyncio

        # Prioritized candidate models in case of temporary high demand (503 / 429) on Google's servers
        candidates = [self.gemini_model]
        for fallback in ["gemini-flash-latest", "gemini-3.5-flash", "gemini-3.7-flash", "gemini-2.5-pro"]:
            if fallback not in candidates:
                candidates.append(fallback)

        last_error = None
        async with httpx.AsyncClient(timeout=45.0) as client:
            for model_name in candidates:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={self.gemini_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.1,
                        "responseMimeType": "application/json"
                    }
                }

                # Try up to 2 attempts per candidate model
                for attempt in range(2):
                    try:
                        resp = await client.post(url, json=payload)
                        if resp.status_code == 200:
                            data = resp.json()
                            text = data["candidates"][0]["content"]["parts"][0]["text"]
                            return json.loads(text)
                        elif resp.status_code in (503, 429):
                            # Temporary high demand on Google's endpoint: wait 1.5 seconds and retry
                            last_error = f"Gemini API returned status {resp.status_code} on {model_name} (temporary high demand)."
                            await asyncio.sleep(1.5)
                        else:
                            last_error = f"Gemini API returned status {resp.status_code}: {resp.text[:200]}"
                            break # Try next candidate model
                    except Exception as e:
                        last_error = str(e)
                        await asyncio.sleep(1.0)

        raise RuntimeError(
            f"Google Gemini is currently experiencing high demand. Please try clicking 'Generate AI Digest' again in a few moments. (Details: {last_error})"
        )

    async def _call_openai(self, prompt: str) -> Dict[str, Any]:
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": self.openai_model,
            "messages": [
                {"role": "system", "content": "You are DevUpdate AI. Ground every answer strictly in factual source text. Always reply with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Bearer {self.openai_key}"},
                json=payload
            )
            if resp.status_code != 200:
                raise RuntimeError(f"OpenAI API returned status {resp.status_code}: {resp.text}")
            content = resp.json()["choices"][0]["message"]["content"]
            return json.loads(content)

llm_service = LLMService()
