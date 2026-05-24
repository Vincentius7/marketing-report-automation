import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests
from google import genai

BASE_DIR = Path(__file__).resolve().parents[1]
PROMPT_PATH = BASE_DIR / "prompts" / "weekly_marketing_report.md"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

KST = timezone(timedelta(hours=9))
now = datetime.now(KST)
today = now.strftime("%Y-%m-%d")
report_title = f"{today} 마케팅 주간 리포트"
report_file = REPORTS_DIR / f"{today}-marketing-report.md"

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
NOTION_API_KEY = os.environ["NOTION_API_KEY"]
NOTION_DATABASE_ID = os.environ["NOTION_DATABASE_ID"]
DISCORD_WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]

prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
prompt = prompt_template.replace("{report_title}", report_title)

client = genai.Client(api_key=GEMINI_API_KEY)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
)

report_md = (response.text or "").strip()

if not report_md:
    raise RuntimeError("Gemini 응답이 비어 있습니다.")

report_file.write_text(report_md, encoding="utf-8")

def split_text(text: str, max_len: int = 1800):
    chunks = []
    current = ""

    for line in text.splitlines():
        if len(current) + len(line) + 1 > max_len:
            if current.strip():
                chunks.append(current.strip())
            current = line
        else:
            current += ("\n" if current else "") + line

    if current.strip():
        chunks.append(current.strip())

    return chunks

notion_headers = {
    "Authorization": f"Bearer {NOTION_API_KEY}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}

children = []
for chunk in split_text(report_md):
    children.append(
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": chunk
                        }
                    }
                ]
            },
        }
    )

notion_payload = {
    "parent": {"database_id": NOTION_DATABASE_ID},
    "properties": {
        "제목": {
            "title": [
                {
                    "text": {
                        "content": report_title
                    }
                }
            ]
        },
        "작성일": {
            "date": {
                "start": today
            }
        },
        "주차": {
            "number": int(now.strftime("%V"))
        },
        "리포트 유형": {
            "select": {
                "name": "주간 마케팅 인사이트"
            }
        },
        "상태": {
            "select": {
                "name": "생성완료"
            }
        }
    },
    "children": children,
}


notion_res = requests.post(
    "https://api.notion.com/v1/pages",
    headers=notion_headers,
    json=notion_payload,
    timeout=30,
)
notion_res.raise_for_status()

notion_page_url = notion_res.json().get("url", "")

summary_lines = []
for line in report_md.splitlines():
    stripped = line.strip()
    if stripped and not stripped.startswith("#"):
        summary_lines.append(f"- {stripped}")
    if len(summary_lines) >= 5:
        break

discord_content = "\n".join([
    f"**{report_title}**",
    "",
    "요약:",
    *summary_lines,
    "",
    f"Notion: {notion_page_url}",
])

discord_res = requests.post(
    DISCORD_WEBHOOK_URL,
    json={"content": discord_content},
    timeout=30,
)
discord_res.raise_for_status()

print("Report generated successfully.")
print(report_file)
print(notion_page_url)
