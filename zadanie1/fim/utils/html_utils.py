import json
from datetime import datetime
from typing import Dict, Any


def load_meniny_data(path: str) -> Dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def get_meniny_for_date(meniny_data: Dict, date: datetime) -> str:
    """Získa meno z meniny.json pre dané dátum."""
    month = str(date.month)
    day = str(date.day)

    if month in meniny_data and day in meniny_data[month]:
        return meniny_data[month][day]
    return "Bez mena"


def generate_dynamic_html(meniny_data: Dict[str, Any]) -> str:
    """Vygeneruje kompletný dynamický HTML obsah."""
    now = datetime.now()
    day_names_sk = ["Pondelok", "Utorok", "Streda", "Štvrtok", "Piatok", "Sobota", "Nedeľa"]
    months_sk = ["", "január", "február", "marec", "apríl", "máj", "jún",
                 "júl", "august", "september", "október", "november", "december"]

    day_name = day_names_sk[now.weekday()]
    date_str = f"{day_name}, {now.day}. {months_sk[now.month]} {now.year}"
    meniny = get_meniny_for_date(meniny_data, now)

    return f'''        <div class="date">{date_str}</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">{meniny}</div>'''

def inject_dynamic_html(html: str, dynamic_div_id: str, new_content: str) -> str:
    """Nahradí celý obsah DIV-u s daným ID."""
    start_pattern = f'<div id="{dynamic_div_id}">'
    start_idx = html.find(start_pattern)

    if start_idx == -1:
        return html

    # find the start of the content inside the DIV
    content_start = start_idx + len(start_pattern)

    # find the end of the DIV, taking into account nested DIVs
    depth = 1
    i = content_start

    while i < len(html) and depth > 0:
        next_open = html.find('<div', i)
        next_close = html.find('</div>', i)

        if next_close == -1:
            return html  # Chybný HTML

        if next_open != -1 and next_open < next_close:
            depth += 1
            i = next_open + 4
        else:
            depth -= 1
            if depth == 0:
                content_end = next_close
                break
            i = next_close + 6

    # replace the whole content inside the DIV
    return (
        html[:content_start] +
        '\n' + new_content + '\n    ' +
        html[content_end:]
    )