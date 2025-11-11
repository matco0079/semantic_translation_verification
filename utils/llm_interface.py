"""
OpenAI LLM Interface with Pydantic Structured Output Support

This module provides a clean interface to OpenAI's API with structured output capabilities
using Pydantic models for type-safe, validated responses.
"""

import os
import time
import logging
from typing import Optional, Type, TypeVar, Union, Any
from openai import OpenAI
from pydantic import BaseModel
from dotenv import load_dotenv
from utils.logger import get_logger


T = TypeVar('T', bound=BaseModel)


class LLMInterface:
    """
    Clean OpenAI API wrapper with structured output support via Pydantic.
    Focused on translation verification with type-safe responses.
    """
    
    MODEL_CONFIGS = {
        "gpt-5": {"context": 1000000, "max_output": 100000, "supports_structured": True},
        "gpt-5-mini": {"context": 1000000, "max_output": 100000, "supports_structured": True},
        "gpt-5-nano": {"context": 1000000, "max_output": 100000, "supports_structured": True},
        "gpt-5-pro": {"context": 1000000, "max_output": 100000, "supports_structured": True},
        "o3": {"context": 200000, "max_output": 100000, "supports_structured": True},
        "o4": {"context": 200000, "max_output": 100000, "supports_structured": True},
        "gpt-4.1-2025-04-14": {"context": 1000000, "max_output": 32000, "supports_structured": True},
        "gpt-4o": {"context": 128000, "max_output": 16384, "supports_structured": True},
        "gpt-4o-mini": {"context": 128000, "max_output": 16384, "supports_structured": True},
    }

    def __init__(
        self, 
        model_name: str = "gpt-5", 
        api_key: Optional[str] = None,
        reasoning_effort: Optional[str] = None
    ):
        """
        Initialize OpenAI client with structured output support.
        
        Args:
            model_name: OpenAI model to use
            api_key: Optional API key (defaults to environment variable)
            reasoning_effort: Optional reasoning effort for reasoning models
        """
        load_dotenv()
        
        self.client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.model_name = model_name
        self.reasoning_effort = reasoning_effort
        self.logger = get_logger('translation_verification.llm_interface')
        
        if model_name not in self.MODEL_CONFIGS:
            self.logger.warning(f"Model {model_name} not in known configs, using defaults")
    
    def is_reasoning_model(self) -> bool:
        """Check if current model supports reasoning effort."""
        reasoning_patterns = ["o3", "o4", "gpt-5"]
        return any(pattern in self.model_name.lower() for pattern in reasoning_patterns)
    
    def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 1.0,
        max_retries: int = 3,
        **kwargs
    ) -> T:
        """
        Generate a structured response using OpenAI's beta.chat.completions.parse().
        
        Args:
            prompt: User prompt
            response_model: Pydantic model class for response structure
            system_prompt: Optional system message
            temperature: Sampling temperature (ignored for GPT-5 models)
            max_retries: Number of retries for failed requests
            **kwargs: Additional parameters for the API call
            
        Returns:
            Parsed Pydantic model instance
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        request_params = {
            "model": self.model_name,
            "messages": messages,
            "response_format": response_model,
        }
        
        # Add temperature only if not GPT-5
        if "gpt-5" not in self.model_name.lower():
            request_params["temperature"] = temperature
        
        # Add reasoning effort for reasoning models
        if self.is_reasoning_model() and self.reasoning_effort:
            request_params["reasoning_effort"] = self.reasoning_effort
        
        # Add any additional parameters
        request_params.update(kwargs)
        
        # Log the request
        self.logger.info("="*60)
        self.logger.info("LLM STRUCTURED API CALL")
        self.logger.info(f"Model: {self.model_name}")
        self.logger.info(f"Response Model: {response_model.__name__}")
        if "gpt-5" not in self.model_name.lower():
            self.logger.info(f"Temperature: {temperature}")
        if self.reasoning_effort:
            self.logger.info(f"Reasoning Effort: {self.reasoning_effort}")
        
        prompt_preview = prompt[:400] + "..." if len(prompt) > 400 else prompt
        self.logger.info(f"Prompt Preview: {prompt_preview}")
        self.logger.info("="*60)
        
        start_time = time.time()
        last_error = None
        
        for attempt in range(max_retries):
            try:
                # Use the parse method for structured output
                response = self.client.beta.chat.completions.parse(
                    **request_params
                )
                
                # Extract the parsed content
                parsed_response = response.choices[0].message.parsed
                
                # Log success
                elapsed_time = time.time() - start_time
                self.logger.info("="*60)
                self.logger.info("LLM STRUCTURED API RESPONSE")
                self.logger.info(f"Response Time: {elapsed_time:.2f}s")
                self.logger.info(f"Response Model: {type(parsed_response).__name__}")
                
                # Log a summary of the response
                if hasattr(parsed_response, 'fixes'):
                    self.logger.info(f"Fixes Found: {len(parsed_response.fixes)}")
                
                self.logger.info("="*60)
                
                return parsed_response
                
            except Exception as e:
                last_error = e
                self.logger.warning(f"Attempt {attempt + 1} failed: {str(e)}")
                
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    self.logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
        
        # All retries failed
        elapsed_time = time.time() - start_time
        self.logger.error("="*60)
        self.logger.error("LLM STRUCTURED API ERROR")
        self.logger.error(f"All {max_retries} attempts failed after {elapsed_time:.2f}s")
        self.logger.error(f"Last Error: {str(last_error)}")
        self.logger.error("="*60)
        
        raise last_error or Exception("All retry attempts failed")
    
    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 1.0,
        **kwargs
    ) -> str:
        """
        Generate a text response (fallback for non-structured outputs).
        
        Args:
            prompt: User prompt
            system_prompt: Optional system message
            temperature: Sampling temperature
            **kwargs: Additional parameters
            
        Returns:
            Text response
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        request_params = {
            "model": self.model_name,
            "messages": messages,
        }
        
        # Add temperature only if not GPT-5
        if "gpt-5" not in self.model_name.lower():
            request_params["temperature"] = temperature
        
        # Add reasoning effort for reasoning models
        if self.is_reasoning_model() and self.reasoning_effort:
            request_params["reasoning_effort"] = self.reasoning_effort
        
        request_params.update(kwargs)
        
        response = self.client.chat.completions.create(**request_params)
        return response.choices[0].message.content
    
    def estimate_tokens(self, text: str) -> int:
        """
        Rough estimation of token count.
        
        Args:
            text: Text to estimate tokens for
            
        Returns:
            Estimated token count
        """
        return len(text) // 4