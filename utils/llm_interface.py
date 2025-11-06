# OpenAI-only LLM Interface Module for Translation Verification
# Supports structured outputs for consistent JSON responses

import os
import time
import logging
from openai import OpenAI
from dotenv import load_dotenv
from typing import Optional, Dict, Any

class LLM:
    """
    A wrapper class for OpenAI API with structured output support.
    Focused on translation verification tasks.
    """
    
    # Model configurations
    MODEL_CONFIGS = {
        # GPT-5 models
        "gpt-5": {"context": 1000000, "max_output": 100000},
        "gpt-5-mini": {"context": 1000000, "max_output": 100000},
        "gpt-5-nano": {"context": 1000000, "max_output": 100000},
        "gpt-5-pro": {"context": 1000000, "max_output": 100000},
        # OpenAI models
        "o3": {"context": 200000, "max_output": 100000},
        "o4": {"context": 200000, "max_output": 100000},
        "gpt-4.1-2025-04-14": {"context": 1000000, "max_output": 32000},
        "gpt-4o": {"context": 128000, "max_output": 16384},
        "gpt-4o-mini": {"context": 128000, "max_output": 16384},
    }

    def __init__(self, api_key=None, model_name="gpt-5", reasoning_effort=None):
        """
        Initialize an OpenAI client.
        
        Args:
            api_key: API key. If None, falls back to environment variables.
            model_name: Specific model name. Defaults to "gpt-5".
            reasoning_effort: Optional reasoning effort for reasoning models.
        """
        # Load environment variables
        load_dotenv()
        
        # Initialize OpenAI client
        self.client = OpenAI(api_key=api_key)
        self.model_name = model_name
        self.reasoning_effort = reasoning_effort
        
        self.conversation_history = []
        self.system_message = None

    def is_reasoning_model(self, model_name: str = None) -> bool:
        """Check if the model is a reasoning model."""
        model = model_name or self.model_name
        reasoning_patterns = ["o3", "o4", "gpt-5"]
        return any(pattern in model.lower() for pattern in reasoning_patterns)

    def reset_conversation(self):
        """Clear conversation history and system message."""
        self.conversation_history = []
        self.system_message = None

    def add_message(self, role, content):
        """Add a message to the conversation."""
        if role == "system":
            self.system_message = content
        elif role in ["user", "assistant"]:
            self.conversation_history.append({"role": role, "content": content})

    def chat(self, user_input, *, system_input=None, temperature=1.0, operation_type="chat"):
        """
        Main inference call.
        
        Args:
            user_input: The user's message.
            system_input: Optional system message for this turn.
            temperature: Sampling temperature. Defaults to 1.0.
            operation_type: Type of operation for logging.
            
        Returns:
            Assistant's text response.
        """
        if system_input is not None:
            self.system_message = system_input

        self.add_message("user", user_input)
        
        assistant_response_text = ""
        
        # Get logger instance
        from utils.logger import get_logger
        logger = get_logger('translation_verification.llm_interface')
        
        # Log the API call
        logger.info("="*60)
        logger.info(f"LLM API CALL - {operation_type}")
        logger.info(f"Model: {self.model_name}")
        logger.info(f"Temperature: {temperature}")
        
        if self.reasoning_effort:
            logger.info(f"Reasoning Effort: {self.reasoning_effort}")
        
        # Log prompt details
        prompt_length = len(user_input)
        logger.info(f"Prompt Length: {prompt_length} characters")
        
        if logger.isEnabledFor(logging.DEBUG):
            # Log full prompt in debug mode (up to 3000 chars)
            truncated_prompt = user_input[:3000] + "\n...TRUNCATED..." if len(user_input) > 3000 else user_input
            logger.debug(f"Full Prompt:\n{truncated_prompt}")
            if system_input:
                logger.debug(f"System Message: {system_input}")
        else:
            # Log preview in info mode
            truncated_prompt = user_input[:400] + "..." if len(user_input) > 400 else user_input
            logger.info(f"Prompt Preview: {truncated_prompt}")
        
        logger.info("Sending request...")
        logger.info("="*60)
        
        # Track timing
        start_time = time.time()

        try:
            # Build messages for API
            messages = []
            if self.system_message:
                messages.append({"role": "system", "content": self.system_message})
            messages.extend(self.conversation_history)
            
            request_payload = {
                "model": self.model_name,
                "messages": messages,
                "temperature": temperature
            }
            
            # Add reasoning_effort for reasoning models
            if self.is_reasoning_model() and self.reasoning_effort:
                request_payload["reasoning_effort"] = self.reasoning_effort
            
            response = self.client.chat.completions.create(**request_payload)
            assistant_response_text = response.choices[0].message.content

            self.add_message("assistant", assistant_response_text)
            
            # Log the response
            elapsed_time = time.time() - start_time
            logger.info("="*60)
            logger.info(f"LLM API RESPONSE - {operation_type}")
            logger.info(f"Response Time: {elapsed_time:.2f}s")
            logger.info(f"Response Length: {len(assistant_response_text)} characters")
            
            if logger.isEnabledFor(logging.DEBUG):
                # Log full response in debug mode (up to 3000 chars)
                truncated_response = assistant_response_text[:3000] + "\n...TRUNCATED..." if len(assistant_response_text) > 3000 else assistant_response_text
                logger.debug(f"Full Response:\n{truncated_response}")
            else:
                # Log preview in info mode
                if len(assistant_response_text) > 500:
                    truncated_response = assistant_response_text[:500] + "..."
                    logger.info(f"Response Preview: {truncated_response}")
                else:
                    logger.info(f"Response: {assistant_response_text}")
            
            logger.info("="*60)

        except Exception as e:
            # Log the error
            elapsed_time = time.time() - start_time
            logger.error("="*60)
            logger.error(f"LLM API ERROR - {operation_type}")
            logger.error(f"Model: {self.model_name}")
            logger.error(f"Error after {elapsed_time:.2f}s: {str(e)}")
            logger.error(f"Error Type: {type(e).__name__}")
            
            if logger.isEnabledFor(logging.DEBUG):
                import traceback
                logger.debug("Full Traceback:")
                logger.debug(traceback.format_exc())
            
            logger.error("="*60)
            
            error_message = f"Error during OpenAI API call: {e}"
            print(error_message)
            assistant_response_text = error_message
        
        self.reset_conversation()
        return assistant_response_text