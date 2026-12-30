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
page = """<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>今日の志木</title><style>*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#f7f5ee;color:#192f31;font:1.5rem/1.65 "Hiragino Kaku Gothic ProN","Yu Gothic",sans-serif}main{max-width:40rem;margin:auto;padding:1rem clamp(.85rem,4vw,2rem) 3rem;overflow-wrap:anywhere}header{border-top:6px solid #234e54;padding:.75rem 0}h1{font-size:clamp(2.5rem,9vw,3.75rem);line-height:1.15;margin:.2rem 0}header p{margin:.4rem 0;font-weight:600}figure{margin:0;background:white;border:1px solid #aebfbb;border-radius:16px;overflow:hidden}figure svg{display:block;width:100%;height:auto}figcaption,li{padding:1rem}h2,summary{font-weight:750;font-size:1.55rem;line-height:1.4}figcaption h2{margin:0 0 .5rem}h2{margin:1.5rem 0 .55rem}small,footer{display:block;font-size:1.375rem;color:#425454}a{color:#07565c;text-underline-offset:.18em}li a,figcaption a{display:block;font-weight:700}ul{padding:0;list-style:none;margin:0}li{background:white;border-bottom:1px solid #bbc7c3}li p{margin:.45rem 0 0}summary{cursor:pointer;padding:1rem;background:#e1ece8;border-radius:8px}footer{margin-top:2rem}footer p{margin:.25rem 0}a:focus-visible,summary:focus-visible{outline:3px solid #a64613;outline-offset:2px}#aged{background:#fff0bc;padding:1rem}</style><main data-date="__ISO__"><header><h1>今日の志木</h1><p>__DATE__（__DAY__）</p></header><p id="aged" hidden>これは前回取得した情報です。最新の予定は市のカレンダーをご確認ください。</p><figure><div><svg viewBox="0 24 600 218" width="100%" style="display:block;max-width:600px;margin:auto" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg"><rect width="600" height="250" rx="18" fill="#dcefe6"/><circle cx="525" cy="46" r="31" fill="#f3c969"/><path d="M0 186 Q110 133 238 185 T485 180 T650 169 V250 H0Z" fill="#78aa8e"/><path d="M0 220 Q160 168 326 215 T600 207 V250 H0Z" fill="#377e83"/><path d="M0 150 Q130 88 240 144 T470 132 T610 129 L610 169 Q503 132 460 153 T230 162 T0 173Z" fill="#577e6e"/><g fill="none" stroke="#355660" stroke-width="7"><path d="M80 165h300M98 161v-28h264v28M130 134v27m38-27v27m38-27v27m38-27v27m38-27v27m38-27v27"/><path d="M110 165v28m238-28v25"/></g></svg></div><figcaption><h2>市役所からのお知らせ</h2>__FEATURE__</figcaption></figure><h2>この日の予定</h2>__AGENDA__<p>__CAL__</p><details><summary>ほかのお知らせを読む</summary>__NEWS__</details><footer><p>市民による試験版</p><p>取得日時　__STAMP__（日本時間）</p></footer></main><script>function checkDate(){document.getElementById('aged').hidden=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date())===document.querySelector('main').dataset.date}checkDate();setInterval(checkDate,60000)
async function loadCurrent(){
 try{
  const response=await fetch('https://raw.githubusercontent.com/ichirohns-jpg/ShikiConcierge-18/main/kyo-shiki/index.html',{cache:'no-store'});
  if(!response.ok)return;
  const updated=new DOMParser().parseFromString(await response.text(),'text/html').querySelector('main[data-date]');
  if(updated && updated.dataset.date>=document.querySelector('main').dataset.date){document.querySelector('main').replaceWith(updated);checkDate()}
 }catch{checkDate()}
}
loadCurrent();setInterval(loadCurrent,3600000)</script></html>"""
for key,value in {'SHORT':f'{now.month}月{now.day}日','FEATURE':news[0],'DATE':f'{now.year}年{now.month}月{now.day}日','DAY':'月火水木金土日'[now.weekday()],'ISO':now.date().isoformat(),'AGENDA':agenda,'CAL':anchor(calendar,'志木市の公式カレンダーを見る'),'NEWS':listing(news[1:]) if len(news)>1 else '<p>ほかのお知らせはありません。</p>','STAMP':now.strftime('%Y/%m/%d %H:%M')}.items():
    page = page.replace('__'+key+'__',value)
Path(__file__).with_name('index.html').write_text(page,encoding='utf-8')
