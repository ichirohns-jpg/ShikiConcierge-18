"""Build the trial page from the two public City of Shiki sources."""
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from lxml import html

base = 'https://www.city.shiki.lg.jp'
feed = base + '/rss/10/list1.xml'
calendar = base + '/calendar/'
now = datetime.now(timezone(timedelta(hours=9)))
def read(url):
    with urlopen(url, timeout=35) as response:
        if urlparse(response.geturl()).hostname != 'www.city.shiki.lg.jp':
            raise ValueError('Unexpected source')
        return response.read()
def anchor(url, title):
    url = urljoin(base, url)
    if not url.startswith(base + '/'):
        raise ValueError('Unexpected article URL')
    return f'<a href="{escape(url, quote=True)}">{escape(title)}</a>'
def listing(items):
    return '<ul>' + ''.join('<li>' + item + '</li>' for item in items) + '</ul>'
rss = ET.fromstring(read(feed))
news = []
for article in rss.findall('{*}item')[:12]:
    title = article.findtext('{*}title')
    date = datetime.fromisoformat(article.findtext('{*}date')).astimezone(now.tzinfo)
    news.append(f'<small>{date.month}月{date.day}日 市掲載</small>' + anchor(article.findtext('{*}link'), title))
if not news:
    raise ValueError('Missing RSS items')
doc = html.fromstring(read(calendar).decode('utf-8-sig'))
month = doc.xpath('normalize-space(//*[@id="calendar_detail_list"]//h2[1])')
days = doc.xpath('//*[@id="calendar_detail_list_main"]/dl[.//span[@class="t_day"]/span[text()=$day]]',day=str(now.day))
events = []
if month == f'{now.year}年{now.month}月' and len(days) == 1:
    for box in days[0].xpath('.//div[@class="cal_event_box"]'):
        link = box.xpath('.//span[@class="article_title"]/a')[0]
        details = {}
        for row in box.xpath('./dl'):
            label = row.xpath('string(dt/img/@alt)')
            details[label] = ' '.join(row.xpath('string(dd)').split())
        recurring = '毎' in details.get('開催期間','')
        info = ' ／ '.join(details.get(k,'') for k in ('開催時間','開催場所') if details.get(k))
        events.append(('<small>定例予定 · 当日の実施は要確認</small>' if recurring else '') + anchor(link.get('href'),link.text_content().strip()) + '<p>'+escape(info)+'</p>')
    agenda = listing(events) if events else '<p>市のカレンダーに、この日の掲載はありません。</p>'
else:
    agenda = '<p>当日分を確認できていません。市のカレンダーをご覧ください。</p>'
page = """<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>今日の志木</title><style>
*{box-sizing:border-box}body{margin:0;background:#faf8f0;color:#173b36;font:1.5rem/1.65 system-ui,sans-serif}main{max-width:44rem;margin:auto;padding:1.25rem}header{border-bottom:5px solid #25705b}h1{font-size:clamp(2.5rem,9vw,4rem);line-height:1.1;margin:.3em 0}h2{font-size:1.55rem;margin:1.6em 0 .4em}ul{list-style:none;padding:0;margin:0}li{background:white;border-bottom:1px solid #cbd6cf;padding:1em}li p{margin:.35em 0 0}small{display:block;font-size:1.375rem;color:#263e37;font-weight:600}a{color:#075648;text-underline-offset:.2em}li a{font-weight:700;display:block;padding:.2em 0}footer{margin-top:2em}a:focus-visible{outline:3px solid #ac5109}</style><main data-date="__ISO__"><header><small>市民による試験版</small><h1>今日の志木</h1><p>__DATE__（__DAY__）の情報</p></header><p id="aged" hidden>これは前回取得した情報です。最新の予定は市のカレンダーをご確認ください。</p><figure style="margin:1.25em 0"><div><svg viewBox="0 0 600 250" width="100%" style="display:block;max-width:600px;margin:auto" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg"><rect width="600" height="250" rx="18" fill="#dcefe6"/><circle cx="525" cy="46" r="31" fill="#f3c969"/><path d="M0 186 Q110 133 238 185 T485 180 T650 169 V250 H0Z" fill="#78aa8e"/><path d="M0 220 Q160 168 326 215 T600 207 V250 H0Z" fill="#377e83"/><g transform="rotate(-4 215 122)"><rect x="49" y="38" width="335" height="164" rx="12" fill="#fffdf5"/><path d="M61 38h311q12 0 12 12v34H49V50q0-12 12-12" fill="#235748"/><g text-anchor="middle" font-family="system-ui,sans-serif" font-weight="700"><text x="216" y="73" font-size="30" fill="white">今日の志木</text><text x="216" y="157" font-size="55" fill="#193d35">__SHORT__</text></g></g></svg></div><figcaption style="padding:.65em 0"><strong>市役所からのお知らせ</strong><br>__FEATURE__</figcaption></figure><h2>この日の予定</h2>__AGENDA__<p>__CAL__</p><h2>市役所からの新着</h2>__NEWS__<footer><p>取得日時　__STAMP__（日本時間）</p></footer></main><script>function checkDate(){document.getElementById('aged').hidden=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date())===document.querySelector('main').dataset.date}checkDate();setInterval(checkDate,60000)
async function loadCurrent(){
 try{
  const response=await fetch('https://raw.githubusercontent.com/ichirohns-jpg/ShikiConcierge-18/main/kyo-shiki/index.html',{cache:'no-store'});
  if(!response.ok)return;
  const updated=new DOMParser().parseFromString(await response.text(),'text/html').querySelector('main[data-date]');
  if(updated && updated.dataset.date>=document.querySelector('main').dataset.date){document.querySelector('main').replaceWith(updated);checkDate()}
 }catch{checkDate()}
}
loadCurrent();setInterval(loadCurrent,3600000)</script></html>"""
for key,value in {'SHORT':f'{now.month}月{now.day}日','FEATURE':news[0],'DATE':f'{now.year}年{now.month}月{now.day}日','DAY':'月火水木金土日'[now.weekday()],'ISO':now.date().isoformat(),'AGENDA':agenda,'CAL':anchor(calendar,'志木市の公式カレンダーを見る'),'NEWS':listing(news),'STAMP':now.strftime('%Y/%m/%d %H:%M')}.items():
    page = page.replace('__'+key+'__',value)
Path(__file__).with_name('index.html').write_text(page,encoding='utf-8')
