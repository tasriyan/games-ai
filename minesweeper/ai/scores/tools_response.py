import logging

logger = logging.getLogger(__name__)


def is_record_achieved(result: dict) -> bool:
    """
    Parse LangChain agent result to determine if a new record was achieved
    
    Args:
        result: Dict containing 'input', 'output', and 'intermediate_steps'
        
    Returns:
        bool: True if new record was achieved, False otherwise
    """
    try:
        # Get intermediate steps
        intermediate_steps = result.get("intermediate_steps", [])
        
        # Look for hall_of_fame tool output
        for step in intermediate_steps:
            if isinstance(step, tuple) and len(step) == 2:
                action, observation = step
                
                # Check if this was the hall_of_fame tool
                if hasattr(action, 'tool') and action.tool == 'hall_of_fame':
                    # Check the tool's raw output for record indicators
                    tool_output = str(observation)
                    logger.info(f"Found hall_of_fame tool output: {tool_output}")
                    
                    # Look for record achievement patterns
                    if "NEW HIGH SCORE" in tool_output or "FIRST RECORD" in tool_output:
                        logger.info("Record achieved!")
                        return True
                    else:
                        logger.info("No record achieved")
                        return False
        
        # If no hall_of_fame tool found, return False
        logger.warning("No hall_of_fame tool output found in intermediate steps")
        return False
        
    except Exception as e:
        logger.error(f"Error parsing result: {e}")
        return False


def get_tool_message(result: dict) -> str:
    """
    Extract the raw tool message from LangChain agent result
    
    Args:
        result: Dict containing 'input', 'output', and 'intermediate_steps'
        
    Returns:
        str: Raw tool output message, or agent's final output if tool not found
    """
    try:
        # Get intermediate steps
        intermediate_steps = result.get("intermediate_steps", [])
        
        # Look for hall_of_fame tool output
        for step in intermediate_steps:
            if isinstance(step, tuple) and len(step) == 2:
                action, observation = step
                
                # Check if this was the hall_of_fame tool
                if hasattr(action, 'tool') and action.tool == 'hall_of_fame':
                    tool_output = str(observation)
                    logger.info(f"Extracted tool message: {tool_output}")
                    return tool_output
        
        # Fallback to agent's final output
        fallback = result.get("output", "")
        logger.info(f"No tool output found, using agent output: {fallback}")
        return fallback
        
    except Exception as e:
        logger.error(f"Error extracting tool message: {e}")
        return result.get("output", "Error occurred")
