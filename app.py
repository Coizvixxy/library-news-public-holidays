from flask import Flask, render_template, request
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import os
import re
from collections import defaultdict
import json

app = Flask(__name__)

def extract_year_from_url(url: str) -> int:
    match = re.search(r"year-(\d{4})", url)
    if match:
        return int(match.group(1))
    return datetime.now().year


def parse_date(date_str: str, year: int):
    # 支援中文（10月01日）與英文（October 1）
    raw = date_str.strip()

    # 中文格式：10月01日 或 1月1日
    m_cn = re.match(r"^(\d{1,2})月(\d{1,2})日", raw)
    if m_cn:
        month = int(m_cn.group(1))
        day = int(m_cn.group(2))
        try:
            return datetime(year, month, day)
        except ValueError:
            return None

    # 英文格式：October 1, Jan 1（允許縮寫）
    month_map = {
        'january': 1, 'jan': 1,
        'february': 2, 'feb': 2,
        'march': 3, 'mar': 3,
        'april': 4, 'apr': 4,
        'may': 5,
        'june': 6, 'jun': 6,
        'july': 7, 'jul': 7,
        'august': 8, 'aug': 8,
        'september': 9, 'sep': 9, 'sept': 9,
        'october': 10, 'oct': 10,
        'november': 11, 'nov': 11,
        'december': 12, 'dec': 12,
    }
    m_en = re.match(r"^([A-Za-z]+)\s+(\d{1,2})", raw)
    if m_en:
        month_name = m_en.group(1).lower()
        day = int(m_en.group(2))
        if month_name in month_map:
            month = month_map[month_name]
            try:
                return datetime(year, month, day)
            except ValueError:
                return None

    return None


def fetch_holidays(url):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    # 获取网页的标题（从 meta property 中）
    title_tag = soup.find("meta", property="og:title")
    if title_tag:
        page_title = title_tag['content']
    else:
        page_title = "No title found"

    year = extract_year_from_url(url)

    holidays = []
    tables = soup.find_all('table', class_='table')
    for table in tables:
        for row in table.find_all('tr')[1:]:
            cols = row.find_all('td')
            if len(cols) == 4:
                date_str = cols[1].text.strip()
                day = cols[2].text.strip()
                name = cols[3].text.strip()
                date = parse_date(date_str, year)
                if date:
                    holidays.append((date, date_str, day, name))

    return sorted(holidays, key=lambda x: x[0]), page_title, year


CHINESE_WEEKDAYS = [
    '星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日'
]


def format_date_for_demo(dt: datetime) -> str:
    # 01/10/2025 (星期三)
    return f"{dt.strftime('%d/%m/%Y')} ({CHINESE_WEEKDAYS[dt.weekday()]})"


def format_date_for_demo_en(dt: datetime) -> str:
    # 01/10/2025 (WED)
    return f"{dt.strftime('%d/%m/%Y')} ({dt.strftime('%a').upper()})"


def build_demo_html(rows, year: int):
    # rows: list[tuple[str formatted_date, str name]]
    parts = []
    parts.append('<!-- Title: 圖書館公眾假期休息通告 -->')
    parts.append('<!-- Publish to: 澳門理工大學圖書館 -->')
    parts.append('<!-- Type: 圖書館通告 -->')
    parts.append(f'<!-- Notice: <p>通告 【待填寫：通告編號】-{year}</p> -->')
    parts.append(f'<!-- URL alias: 【待填寫：通告編號】-{year} -->')
    parts.append('')
    parts.append('<p class="rtejustify">茲通知各讀者，圖書館將於下列公眾假期休息:</p>')
    parts.append('')
    parts.append('<table style="width:100%;max-width:800px;">')
    parts.append('\t<tbody>')
    parts.append('\t\t<tr>')
    parts.append('\t\t\t<th style="width: 30%; text-align: center;">日期</th>')
    parts.append('\t\t\t<th style="width: 70%; text-align: center;">事由</th>')
    parts.append('\t\t</tr>')
    for date_text, name in rows:
        parts.append('\t\t<tr>')
        parts.append(f'\t\t\t<td style="text-align: center;">{date_text}</td>')
        parts.append(f'\t\t\t<td style="text-align: center;">{name}</td>')
        parts.append('\t\t</tr>')
    parts.append('\t</tbody>')
    parts.append('</table>')
    parts.append('')
    parts.append(f'<p><sub>通告 【待填寫：通告編號】-{year}</sub></p>')
    return "\n".join(parts)


def build_demo_html_en(rows, year: int):
    parts = []
    parts.append('<!-- Title: Library Closed for Public Holidays -->')
    parts.append('<!-- Publish to: Macao Polytechnic University Library -->')
    parts.append('<!-- Type: Library Notices -->')
    parts.append(f'<!-- Notice: <p>Notice 【待填寫：通告編號】-{year}</p> -->')
    parts.append(f'<!-- URL alias: 【待填寫：通告編號】-{year} -->')
    parts.append('')
    parts.append('<p class="rtejustify">Please be informed that the Library will be closed on the following public holidays:</p>')
    parts.append('')
    parts.append('<table style="width:100%;max-width:800px;">')
    parts.append('\t<tbody>')
    parts.append('\t\t<tr>')
    parts.append('\t\t\t<th style="width: 30%; text-align: center;">Date</th>')
    parts.append('\t\t\t<th style="width: 70%; text-align: center;">Event</th>')
    parts.append('\t\t</tr>')
    for date_text, name in rows:
        parts.append('\t\t<tr>')
        parts.append(f'\t\t\t<td style="text-align: center;">{date_text}</td>')
        parts.append(f'\t\t\t<td style="text-align: center;">{name}</td>')
        parts.append('\t\t</tr>')
    parts.append('\t</tbody>')
    parts.append('</table>')
    parts.append('')
    parts.append(f'<p><sub>Notice 【待填寫：通告編號】-{year}</sub></p>')
    return "\n".join(parts)


def generate_monthly_demo_files(url: str, output_dir: str, language: str = 'zh'):
    holidays, _page_title, year = fetch_holidays(url)
    by_month = defaultdict(list)
    for date, _date_str, _day, name in holidays:
        by_month[date.month].append((date, name))

    # 確保每月排序
    # 寫入 static/demos 目錄
    static_demos_dir = os.path.join(output_dir, 'static', 'demos')
    os.makedirs(static_demos_dir, exist_ok=True)

    for month in range(1, 13):
        month_rows = sorted(by_month.get(month, []), key=lambda x: x[0])
        # 如果該月沒有假期，不生成檔案
        if not month_rows:
            continue
        if language == 'en':
            formatted_rows = [(format_date_for_demo_en(dt), name) for dt, name in month_rows]
            html = build_demo_html_en(formatted_rows, year)
            filename = os.path.join(static_demos_dir, f"demo_en_{year}_{month:02d}.html")
        else:
            formatted_rows = [(format_date_for_demo(dt), name) for dt, name in month_rows]
            html = build_demo_html(formatted_rows, year)
            filename = os.path.join(static_demos_dir, f"demo_{year}_{month:02d}.html")
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html)

        # 為10月份生成一個與示例相同名稱的 demo.html（中文）或 demo_en.html（英文）
        if month == 10:
            alias_path = os.path.join(static_demos_dir, 'demo_en.html' if language == 'en' else 'demo.html')
            with open(alias_path, 'w', encoding='utf-8') as f:
                f.write(html)

@app.route('/', methods=['GET'])
def index():
    year_param = request.args.get('year', '').strip()
    try:
        year = int(year_param) if year_param else datetime.now().year
    except ValueError:
        year = datetime.now().year

    project_root = os.path.dirname(os.path.abspath(__file__))
    static_demos_dir = os.path.join(project_root, 'static', 'demos')
    os.makedirs(static_demos_dir, exist_ok=True)

    def build_link(filename: str) -> str:
        path = os.path.join(static_demos_dir, filename)
        if os.path.exists(path):
            return f'<a href="/static/demos/{filename}" target="_blank">{filename}</a>'
        return '<span>None</span>'

    rows = []
    for month in range(1, 13):
        zh_name = f"demo_{year}_{month:02d}.html"
        en_name = f"demo_en_{year}_{month:02d}.html"
        zh_path = os.path.join(static_demos_dir, zh_name)
        en_path = os.path.join(static_demos_dir, en_name)
        if os.path.exists(zh_path):
            zh_cell = (
                f"<a href='/view/zh/{year}/{month:02d}' target='_blank'>View</a>"
            )
        else:
            zh_cell = "<span>-</span>"
        if os.path.exists(en_path):
            en_cell = (
                f"<a href='/view/en/{year}/{month:02d}' target='_blank'>View</a>"
            )
        else:
            en_cell = "<span>-</span>"
        rows.append(
            f"<tr><td style='text-align:center;'>{month:02d}</td>"
            f"<td style='text-align:center;'>{zh_cell}</td>"
            f"<td style='text-align:center;'>{en_cell}</td></tr>"
        )

    alias_cn_exists = os.path.exists(os.path.join(static_demos_dir, f"demo_{year}_10.html"))
    alias_en_exists = os.path.exists(os.path.join(static_demos_dir, f"demo_en_{year}_10.html"))
    alias_cn_cell = build_link('demo.html') if alias_cn_exists else "<span style='color:#999;'>None</span>"
    alias_en_cell = build_link('demo_en.html') if alias_en_exists else "<span style='color:#999;'>None</span>"
    alias_row = (
        f"<tr><td style='text-align:center;'>10 (alias)</td>"
        f"<td style='text-align:center;'>{alias_cn_cell}</td>"
        f"<td style='text-align:center;'>{alias_en_cell}</td></tr>"
    )

    html = [
        "<div style='font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif; padding:16px;'>",
        f"<h2 style='margin:0 0 12px;'>Library Public Holidays Demo Files — {year}</h2>",
        f"<p style='margin:0 0 12px;'>Base: <code>http://127.0.0.1:5000/</code> · <a href='/generate?year={year}' target='_blank'>Regenerate this year</a></p>",
        "<form method='get' action='/' style='margin:0 0 16px;'>",
        f"<label>Switch year: <input type='number' name='year' value='{year}' min='2000' max='2100' style='width:100px;'></label>",
        "<button type='submit' style='margin-left:8px;'>Go</button>",
        "</form>",
        "<table style='width:100%;max-width:960px;border-collapse:collapse;'>",
        "<thead>",
        "<tr>",
        "<th style='text-align:center;border-bottom:1px solid #ddd;padding:6px 4px;width:10%;'>Month</th>",
        "<th style='text-align:center;border-bottom:1px solid #ddd;padding:6px 4px;width:45%;'>Chinese</th>",
        "<th style='text-align:center;border-bottom:1px solid #ddd;padding:6px 4px;width:45%;'>English</th>",
        "</tr>",
        "</thead>",
        "<tbody>",
        *rows,
        alias_row,
        "</tbody>",
        "</table>",
        "<p style='color:#666;margin-top:12px;'>— Open: preview static HTML · View/Copy: preview + copyable source. Months without holidays show None.</p>",
        "</div>",
    ]
    return "".join(html)


@app.route('/view/<lang>/<int:year>/<int:month>', methods=['GET'])
def view_file(lang: str, year: int, month: int):
    lang = (lang or 'zh').lower()
    if lang not in ('zh', 'en'):
        return 'Invalid language. Use zh or en.', 400

    project_root = os.path.dirname(os.path.abspath(__file__))
    static_demos_dir = os.path.join(project_root, 'static', 'demos')
    filename = f"demo_{year}_{month:02d}.html" if lang == 'zh' else f"demo_en_{year}_{month:02d}.html"
    file_path = os.path.join(static_demos_dir, filename)

    if not os.path.exists(file_path):
        return f'File not found for {lang} {year}-{month:02d}. Generate first.', 404

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 使用 JSON 打包內容避免 HTML 轉義問題
    payload = json.dumps(content)

    page = [
        "<div style='font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif; padding:16px;'>",
        f"<h2 style='margin:0 0 12px;'>View — {filename}</h2>",
        f"<p style='margin:0 12px 12px 0;'><a href='/'>&larr; Home</a> · <a href='/static/demos/{filename}' target='_blank'>Open static file</a></p>",
        "<div style='display:flex; gap:16px; flex-wrap:wrap;'>",
        "  <div style='flex:1 1 380px; min-width:320px;'>",
        "    <h3 style='margin:8px 0;'>Preview</h3>",
        f"    <iframe src='/static/demos/{filename}' style='width:100%; height:420px; border:1px solid #ddd;'></iframe>",
        "  </div>",
        "  <div style='flex:1 1 380px; min-width:320px;'>",
        "    <h3 style='margin:8px 0;'>Source</h3>",
        "    <textarea id='code' style='width:100%;height:420px;border:1px solid #ddd;padding:8px;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,\"Liberation Mono\",monospace;'></textarea>",
        "    <div style='margin-top:8px;'>",
        "      <button onclick=\"(function(){var t=document.getElementById('code');t.focus();t.select();try{document.execCommand('copy');}catch(e){navigator.clipboard&&navigator.clipboard.writeText(t.value);}})()\">Copy</button>",
        "    </div>",
        "  </div>",
        "</div>",
        f"<script>document.getElementById('code').value = JSON.parse({json.dumps(payload)});</script>",
        "</div>",
    ]
    return "".join(page)


@app.route('/generate', methods=['GET'])
def generate():
    # 允許用 ?year=YYYY 指定年份，預設使用當前年份
    year_param = request.args.get('year', '').strip()
    try:
        year = int(year_param) if year_param else datetime.now().year
    except ValueError:
        year = datetime.now().year

    zh_url = f'https://www.gov.mo/zh-hant/public-holidays/year-{year}/'
    en_url = f'https://www.gov.mo/en/public-holidays/year-{year}/'

    output_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        generate_monthly_demo_files(zh_url, output_dir, language='zh')
        generate_monthly_demo_files(en_url, output_dir, language='en')
        return (
            f'Generated monthly HTML for year {year}: '
            f'Chinese -> demo_{year}_MM.html + demo.html (Oct); '
            f'English -> demo_en_{year}_MM.html + demo_en.html (Oct)'
        )
    except Exception as e:
        return f'Generation failed for year {year}: {e}', 500

if __name__ == '__main__':
    # 啟動服務前先生成 12 個月份的 demo HTML 檔（以及 10 月份的 demo.html / demo_en.html 別名）
    project_root = os.path.dirname(os.path.abspath(__file__))
    # 中文與英文版本（以當前年份生成）
    _year_now = datetime.now().year
    _zh_url = f'https://www.gov.mo/zh-hant/public-holidays/year-{_year_now}/'
    _en_url = f'https://www.gov.mo/en/public-holidays/year-{_year_now}/'
    generate_monthly_demo_files(_zh_url, project_root, language='zh')
    generate_monthly_demo_files(_en_url, project_root, language='en')
    app.run(debug=True)