"""
Global logging configuration for translation verification system.
Provides centralized logging with detailed formatting and automatic log rotation.
"""

import logging
import logging.handlers
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# Create logs directory if it doesn't exist
LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

# Log file paths
MAIN_LOG = LOG_DIR / "translation_verification.log"
ERROR_LOG = LOG_DIR / "errors.log"
DEBUG_LOG = LOG_DIR / "debug.log"

# Log format
DETAILED_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)-25s | %(funcName)-20s | "
    "%(filename)s:%(lineno)d | %(message)s"
)
SIMPLE_FORMAT = "%(asctime)s | %(levelname)-8s | %(message)s"


class CustomFormatter(logging.Formatter):
    """Custom formatter with color support for console output."""
    
    grey = "\x1b[38;21m"
    yellow = "\x1b[33;21m"
    red = "\x1b[31;21m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"
    blue = "\x1b[34m"
    green = "\x1b[32m"
    
    FORMATS = {
        logging.DEBUG: grey + SIMPLE_FORMAT + reset,
        logging.INFO: blue + SIMPLE_FORMAT + reset,
        logging.WARNING: yellow + SIMPLE_FORMAT + reset,
        logging.ERROR: red + DETAILED_FORMAT + reset,
        logging.CRITICAL: bold_red + DETAILED_FORMAT + reset
    }
    
    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt, datefmt='%Y-%m-%d %H:%M:%S')
        return formatter.format(record)


def setup_logger(
    name: str = "translation_verification",
    level: str = "INFO",
    console_output: bool = True,
    file_output: bool = True,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    Set up a logger with both file and console handlers.
    
    Args:
        name: Logger name
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        console_output: Whether to output to console
        file_output: Whether to output to files
        max_bytes: Maximum size of log file before rotation
        backup_count: Number of backup files to keep
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Prevent adding duplicate handlers
    if logger.handlers:
        return logger
    
    logger.setLevel(getattr(logging, level.upper()))
    
    # Console handler with color formatting
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(CustomFormatter())
        console_handler.setLevel(logging.INFO)
        logger.addHandler(console_handler)
    
    # File handlers with rotation
    if file_output:
        # Main log file (INFO and above)
        main_file_handler = logging.handlers.RotatingFileHandler(
            MAIN_LOG,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        main_file_handler.setFormatter(
            logging.Formatter(DETAILED_FORMAT, datefmt='%Y-%m-%d %H:%M:%S')
        )
        main_file_handler.setLevel(logging.INFO)
        logger.addHandler(main_file_handler)
        
        # Error log file (ERROR and above)
        error_file_handler = logging.handlers.RotatingFileHandler(
            ERROR_LOG,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        error_file_handler.setFormatter(
            logging.Formatter(DETAILED_FORMAT, datefmt='%Y-%m-%d %H:%M:%S')
        )
        error_file_handler.setLevel(logging.ERROR)
        logger.addHandler(error_file_handler)
        
        # Debug log file (DEBUG and above) - only if DEBUG level is set
        if level.upper() == "DEBUG":
            debug_file_handler = logging.handlers.RotatingFileHandler(
                DEBUG_LOG,
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding='utf-8'
            )
            debug_file_handler.setFormatter(
                logging.Formatter(DETAILED_FORMAT, datefmt='%Y-%m-%d %H:%M:%S')
            )
            debug_file_handler.setLevel(logging.DEBUG)
            logger.addHandler(debug_file_handler)
    
    return logger


def get_logger(name: str = None, level: str = None) -> logging.Logger:
    """
    Get a logger instance. Creates one if it doesn't exist.
    
    Args:
        name: Logger name (defaults to module name)
        level: Override logging level
    
    Returns:
        Logger instance
    """
    if name is None:
        # Get the name of the calling module
        import inspect
        frame = inspect.currentframe()
        if frame and frame.f_back:
            name = frame.f_back.f_globals.get('__name__', 'translation_verification')
        else:
            name = 'translation_verification'
    
    # Determine level from environment or use default
    if level is None:
        level = os.getenv('LOG_LEVEL', 'INFO')
    
    # For child loggers, ensure parent logger is set up first
    if '.' in name:
        # Get or create the root logger first
        root_name = name.split('.')[0]
        if root_name not in logging.Logger.manager.loggerDict:
            setup_logger(root_name, level)
        
        # Now get the child logger - it will inherit handlers from parent
        child_logger = logging.getLogger(name)
        child_logger.setLevel(getattr(logging, level.upper()))
        return child_logger
    
    # For main logger or new loggers, set up with handlers
    return setup_logger(name, level)


def log_run_info(logger: logging.Logger, run_info: dict):
    """
    Log comprehensive run information at the start of a verification run.
    
    Args:
        logger: Logger instance to use
        run_info: Dictionary containing run information
    """
    logger.info("="*80)
    logger.info("TRANSLATION VERIFICATION RUN STARTED")
    logger.info("="*80)
    
    for key, value in run_info.items():
        logger.info(f"{key}: {value}")
    
    logger.info("-"*80)


def log_exception(logger: logging.Logger, exception: Exception, context: str = None):
    """
    Log an exception with full traceback.
    
    Args:
        logger: Logger instance to use
        exception: Exception to log
        context: Optional context information
    """
    import traceback
    
    logger.error(f"EXCEPTION OCCURRED{f' - Context: {context}' if context else ''}")
    logger.error(f"Exception Type: {type(exception).__name__}")
    logger.error(f"Exception Message: {str(exception)}")
    logger.error("Full Traceback:")
    logger.error(traceback.format_exc())


def log_metrics(logger: logging.Logger, metrics: dict, level: str = "INFO"):
    """
    Log metrics in a structured format.
    
    Args:
        logger: Logger instance to use
        metrics: Dictionary of metrics to log
        level: Logging level to use
    """
    log_func = getattr(logger, level.lower())
    
    log_func("METRICS:")
    for key, value in metrics.items():
        if isinstance(value, dict):
            log_func(f"  {key}:")
            for sub_key, sub_value in value.items():
                log_func(f"    {sub_key}: {sub_value}")
        else:
            log_func(f"  {key}: {value}")


def log_llm_call(logger: logging.Logger, model: str, operation: str, prompt: str = None, 
                 temperature: float = None, reasoning: str = None, tokens: int = None):
    """
    Log an LLM API call with relevant parameters.
    
    Args:
        logger: Logger instance to use
        model: Model name being called
        operation: Type of operation (e.g., 'translation_analysis')
        prompt: Prompt being sent (optional, can be truncated for brevity)
        temperature: Temperature parameter
        reasoning: Reasoning level for applicable models
        tokens: Estimated token count
    """
    logger.info("="*60)
    logger.info("LLM API CALL")
    logger.info(f"Model: {model}")
    logger.info(f"Operation: {operation}")
    
    if temperature is not None:
        logger.info(f"Temperature: {temperature}")
    if reasoning:
        logger.info(f"Reasoning Level: {reasoning}")
    if tokens:
        logger.info(f"Estimated Tokens: {tokens}")
    
    if prompt:
        # In debug mode, log more of the prompt
        if logger.isEnabledFor(logging.DEBUG):
            # Log up to 2000 chars in debug mode
            truncated = prompt[:2000] + "\n...TRUNCATED..." if len(prompt) > 2000 else prompt
            logger.debug(f"Full Prompt:\n{truncated}")
        else:
            # Log first 300 chars in info mode
            truncated = prompt[:300] + "..." if len(prompt) > 300 else prompt
            logger.info(f"Prompt Preview: {truncated}")
    
    logger.info("Sending request...")
    logger.info("="*60)


def log_llm_response(logger: logging.Logger, response: str, latency: float = None, 
                     tokens_used: dict = None, cost: float = None):
    """
    Log an LLM API response with metrics.
    
    Args:
        logger: Logger instance to use
        response: The response text from LLM
        latency: Response time in seconds
        tokens_used: Dictionary with 'input' and 'output' token counts
        cost: Estimated cost of the API call
    """
    logger.info("="*60)
    logger.info("LLM API RESPONSE")
    
    if latency:
        logger.info(f"Response Time: {latency:.2f}s")
    
    if tokens_used:
        logger.info(f"Tokens Used: Input={tokens_used.get('input', 0)}, Output={tokens_used.get('output', 0)}")
    
    if cost:
        logger.info(f"Estimated Cost: ${cost:.4f}")
    
    # Log response preview
    if response:
        logger.info(f"Response Length: {len(response)} characters")
        
        # In debug mode, log more of the response
        if logger.isEnabledFor(logging.DEBUG):
            # Log up to 3000 chars in debug mode
            truncated = response[:3000] + "\n...TRUNCATED..." if len(response) > 3000 else response
            logger.debug(f"Full Response:\n{truncated}")
        else:
            # Log first 500 chars in info mode
            if len(response) > 500:
                truncated = response[:500] + "..."
                logger.info(f"Response Preview: {truncated}")
            else:
                logger.info(f"Response: {response}")
    
    logger.info("="*60)


def log_llm_error(logger: logging.Logger, error: Exception, model: str, operation: str):
    """
    Log an LLM API error.
    
    Args:
        logger: Logger instance to use
        error: The exception that occurred
        model: Model that was being called
        operation: Operation that was being performed
    """
    logger.error("="*60)
    logger.error("LLM API ERROR")
    logger.error(f"Model: {model}")
    logger.error(f"Operation: {operation}")
    log_exception(logger, error, f"LLM call to {model}")
    logger.error("="*60)


# Create default logger instance
default_logger = get_logger()