"""AI engine for training plan generation."""

import json
import logging
from hara.ai.adapters import ClaudeAdapter, OpenAIAdapter
from hara.ai.prompts.loader import load_system_prompt, load_prompt
from hara.ai.schemas import TrainingPlanSchema
from hara.config import settings

logger = logging.getLogger(__name__)


class AIEngine:
    """AI engine for generating and adjusting training plans."""

    def __init__(self):
        if settings.default_llm_provider == "claude":
            self.adapter = ClaudeAdapter()
            logger.info("Using Claude adapter")
        else:
            self.adapter = OpenAIAdapter()
            logger.info("Using OpenAI adapter")

    async def generate_plan(self, context: dict) -> TrainingPlanSchema:
        """Generate training plan using AI."""
        logger.info("Loading prompts...")
        athlete = context.get("athlete")
        language = athlete.language if athlete else "en"
        system_prompt = load_system_prompt(language=language)
        user_prompt = load_prompt("context.md.jinja2", **context)
        user_prompt += "\n\n" + load_prompt("generate_plan.md.jinja2", weeks=context["goal"].weeks_to_race)

        logger.info(f"System prompt length: {len(system_prompt)} chars")
        logger.info(f"User prompt length: {len(user_prompt)} chars")

        logger.info("Calling LLM API...")
        response = await self.adapter.generate(system_prompt, user_prompt)
        logger.info(f"Received response: {len(response)} chars")

        # Log first 200 chars of response for debugging
        logger.debug(f"Response preview: {response[:200]}")

        logger.info("Parsing JSON response...")

        # Extract JSON from markdown code blocks if present
        original_response = response
        if "```json" in response:
            logger.info("Extracting JSON from markdown code block...")
            start = response.find("```json") + 7
            end = response.find("```", start)
            if end == -1:
                logger.warning("Closing ``` not found, using entire response after ```json")
                response = response[start:].strip()
            else:
                response = response[start:end].strip()
            logger.info(f"Extracted JSON: {len(response)} chars")
        elif "```" in response:
            logger.info("Extracting content from code block...")
            start = response.find("```") + 3
            # Skip the language identifier if present
            newline = response.find("\n", start)
            if newline != -1 and newline - start < 20:
                start = newline + 1
            end = response.find("```", start)
            if end == -1:
                logger.warning("Closing ``` not found, using entire response after ```")
                response = response[start:].strip()
            else:
                response = response[start:end].strip()
            logger.info(f"Extracted content: {len(response)} chars")

        try:
            plan_data = json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Extracted response (first 1000 chars): {response[:1000]}")
            logger.error(f"Extracted response (last 500 chars): {response[-500:]}")
            logger.error(f"Original response (first 500 chars): {original_response[:500]}")
            raise

        logger.info(f"Parsed plan data with {len(plan_data.get('weeks', []))} weeks")

        return TrainingPlanSchema.model_validate(plan_data)

    async def adjust_daily_workout(self, context: dict) -> dict:
        """Adjust daily workout based on current condition."""
        logger.info("Adjusting daily workout...")
        athlete = context.get("athlete")
        language = athlete.language if athlete else "en"
        system_prompt = load_system_prompt(language=language)
        user_prompt = load_prompt("adjust_daily.md.jinja2", **context)

        response = await self.adapter.generate(system_prompt, user_prompt)
        return json.loads(response)

    async def generate_today(self, context: dict) -> dict:
        """Generate today's training recommendation."""
        logger.info("Generating today's workout...")
        athlete = context.get("athlete")
        language = athlete.language if athlete else "en"
        logger.info(f"Athlete language: {language}")
        system_prompt = load_system_prompt(language=language)
        user_prompt = load_prompt("generate_today.md.jinja2", **context)

        response = await self.adapter.generate(system_prompt, user_prompt)
        return self._parse_json(response)

    async def generate_week(self, context: dict) -> list[dict]:
        """Generate this week's training plan."""
        logger.info("Generating week's workouts...")
        athlete = context.get("athlete")
        language = athlete.language if athlete else "en"
        system_prompt = load_system_prompt(language=language)
        user_prompt = load_prompt("generate_week.md.jinja2", **context)

        response = await self.adapter.generate(system_prompt, user_prompt)
        data = self._parse_json(response)
        return data.get("workouts", [])

    def _parse_json(self, response: str) -> dict:
        """Parse JSON from response, handling markdown code blocks."""
        original = response
        if "```json" in response:
            start = response.find("```json") + 7
            end = response.find("```", start)
            response = response[start:end].strip() if end != -1 else response[start:].strip()
        elif "```" in response:
            start = response.find("```") + 3
            newline = response.find("\n", start)
            if newline != -1 and newline - start < 20:
                start = newline + 1
            end = response.find("```", start)
            response = response[start:end].strip() if end != -1 else response[start:].strip()

        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            logger.error(f"Response: {response[:500]}")
            raise
