import re
import json

def extract_theme_change(response: str) -> dict:
    """Extract THEME_CHANGE JSON from response"""

    theme_start, json_start, json_end = _validate_json_format(response)
    if theme_start == -1 or json_start == -1 or json_end == -1:
        return {}
    try:
        theme_json = response[json_start:json_end]
        theme_data = json.loads(theme_json)

        # Convert to expected format
        if all(field in theme_data for field in ['mood', 'unrevealed_bg', 'numbers']):
            colors = {
                'mood': str(theme_data['mood']).strip().lower(),
                'unrevealed_bg': theme_data['unrevealed_bg'],
                'unrevealed_fg': theme_data['unrevealed_fg'],
                'empty_bg': theme_data['empty_bg'],
                'flag_bg': theme_data['flag_bg'],
                'mine_bg': theme_data['mine_bg'],
                'number_bg': theme_data['number_bg'],
                'numbers': {int(k): v for k, v in theme_data['numbers'].items()}
            }
            return colors
    except:
        pass

    return {}

def remove_theme_change_pattern(response: str) -> str:
    """Remove THEME_CHANGE pattern from response"""
    theme_start, json_start, json_end = _validate_json_format(response)
    if theme_start == -1 or json_start == -1 or json_end == -1:
        return response

    response = response[:theme_start] + response[json_end:]

    return re.sub(r'\s+', ' ', response).strip()

def _validate_json_format(response) -> tuple:
    theme_start = response.find('THEME_CHANGE:')
    if theme_start == -1:
        theme_start = response.find('THEMECHANGE:')

    if theme_start == -1:
        return -1, -1, -1

    json_start = response.find('{', theme_start)
    if json_start == -1:
        return -1, -1, -1

    # Find matching closing brace
    brace_count = 0
    json_end = json_start
    for i in range(json_start, len(response)):
        if response[i] == '{':
            brace_count += 1
        elif response[i] == '}':
            brace_count -= 1
            if brace_count == 0:
                json_end = i + 1
                break

    if brace_count != 0:
        return -1, -1, -1

    return theme_start, json_start, json_end