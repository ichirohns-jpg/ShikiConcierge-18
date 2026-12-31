"""Build the trial page from the two public City of Shiki sources."""
import re
from datetime import date, datetime, timedelta, timezone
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
def fetch_news():
    rss = ET.fromstring(read(feed))
    news = []
    for article in rss.findall('{*}item')[:12]:
        title = article.findtext('{*}title')
        published = datetime.fromisoformat(article.findtext('{*}date')).astimezone(now.tzinfo)
        news.append(f'<small>{published.month}月{published.day}日 市掲載</small>' + anchor(article.findtext('{*}link'), title))
    return news

# Dated exceptions verified against official notices. End dates are inclusive.
hall = '市民会館仮設会議室'
source = base + '/soshiki/12/26166.html'
closures = [
    (hall, '2026-12-28', '2026-12-28', 17, source),
    (hall, '2026-12-29', '2027-01-03', 0, source),
    (hall, '2027-01-04', '2027-01-04', 17, source),
]
cancelled = {('2026-12-31', '/soshiki/46/21195.html'): '骨盤エクササイズ'}
today = now.date().isoformat()

def active(day):
    return [row for row in closures if row[1] <= day <= row[2]]

def notice(day):
    lines = []
    for venue, _, end, hour, url in active(day):
        last = date.fromisoformat(end)
        status = f'本日{hour}時閉館' if hour else f'{last.month}月{last.day}日まで終日休館'
        lines.append(f'<p><strong>{escape(venue)}は{status}です。</strong></p>')
        lines.append(anchor(url, '市の開館・休館案内'))
    for (when, path), name in cancelled.items():
        if day == when:
            lines.insert(0, f'<p><strong>本日の{escape(name)}は休講です。</strong></p>')
    return ''.join(lines)

# Keep verified notices available through midnight even when publication is delayed.
dates = {d for d, _ in cancelled}
for _, begin, end, _, _ in closures:
    day = date.fromisoformat(begin)
    while day <= date.fromisoformat(end):
        dates.add(day.isoformat())
        day += timedelta(days=1)
templates = ''.join(f'<template data-day="{d}">{notice(d)}</template>' for d in sorted(dates))

def suppressed(day, path, place, hours):
    if (day, urlparse(path).path) in cancelled:
        return True
    for venue, _, _, closing, _ in active(day):
        if venue not in ''.join(place.split()):
            continue
        if not closing:
            return True
        # Do not advertise unknown hours or sessions crossing an early closure.
        times = [int(h)*60 + int(m or 0) for h,m in re.findall(r'(\d{1,2})(?:時|[:：])(\d{1,2})?', hours)]
        if len(times) < 2 or max(times) > closing*60 or min(times) >= closing*60:
            return True
    return False

pending = '<p>当日分を確認できていません。市のカレンダーをご覧ください。</p>'

def fetch_agenda():
    doc = html.fromstring(read(calendar).decode('utf-8-sig'))
    month = doc.xpath('normalize-space(//*[@id="calendar_detail_list"]//h2[1])')
    days = doc.xpath('//*[@id="calendar_detail_list_main"]/dl[.//span[@class="t_day"]/span[text()=$day]]',day=str(now.day))
    if month != f'{now.year}年{now.month}月' or len(days) != 1:
        return pending
    events = []
    for box in days[0].xpath('.//div[@class="cal_event_box"]'):
        link = box.xpath('.//span[@class="article_title"]/a')[0]
        details = {}
        for row in box.xpath('./dl'):
            label = row.xpath('string(dt/img/@alt)')
            details[label] = ' '.join(row.xpath('string(dd)').split())
        if suppressed(today, link.get('href'), details.get('開催場所',''), details.get('開催時間','')):
            continue
        title = link.text_content().strip()
        recurring = '毎' in details.get('開催期間','')
        info = ' ／ '.join(details.get(k,'') for k in ('開催時間','開催場所') if details.get(k))
        status = '定例予定 · 当日の実施は要確認' if recurring else ''
        if any(word in title for word in ('休講', '中止', '休館')):
            status = '休講・中止・休館のお知らせ'
        events.append((f'<small>{status}</small>' if status else '') + anchor(link.get('href'),title) + '<p>'+escape(info)+'</p>')
    return listing(events) if events else '<p>ほかにご案内できる予定はありません。</p>'

try:
    news = fetch_news()
except Exception as exc:
    print('RSS unavailable:', exc)
    news = []
if not news:
    news = [anchor(base, '志木市公式サイトで最新情報をご確認ください。')]
try:
    agenda = fetch_agenda()
except Exception as exc:
    print('Calendar unavailable:', exc)
    agenda = pending
page = """<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>今日の志木</title><style>*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#f7f5ee;color:#192f31;font:1.5rem/1.65 "Hiragino Kaku Gothic ProN","Yu Gothic",sans-serif}main{max-width:40rem;margin:auto;padding:1rem clamp(.85rem,4vw,2rem) 3rem;overflow-wrap:anywhere}header{border-top:6px solid #234e54;padding:.75rem 0}h1{font-size:clamp(2.5rem,9vw,3.75rem);line-height:1.15;margin:.2rem 0}header p{margin:.4rem 0;font-weight:600}figure{margin:0;background:white;border:1px solid #aebfbb;border-radius:16px;overflow:hidden}figure svg{display:block;width:100%;height:auto}figcaption,li{padding:1rem}h2,summary{font-weight:750;font-size:1.55rem;line-height:1.4}figcaption h2{margin:0 0 .5rem}h2{margin:1.5rem 0 .55rem}small,footer{display:block;font-size:1.375rem;color:#425454}a{color:#07565c;text-underline-offset:.18em}li a,figcaption a{display:block;font-weight:700}ul{padding:0;list-style:none;margin:0}li{background:white;border-bottom:1px solid #bbc7c3}li p{margin:.45rem 0 0}summary{cursor:pointer;padding:1rem;background:#e1ece8;border-radius:8px}footer{margin-top:2rem}footer p{margin:.25rem 0}a:focus-visible,summary:focus-visible{outline:3px solid #a64613;outline-offset:2px}#alerts:empty{display:none}#alerts p{margin:.4rem 0}#alerts,#aged{background:#fff0bc;padding:1rem}</style><main data-date="__ISO__"><header><h1>今日の志木</h1><p>__DATE__（__DAY__）</p></header><p id="aged" hidden>本日の予定とお知らせは更新待ちです。</p><section id="alerts" aria-live="polite">__ALERTS__</section>__TEMPLATES__<figure><div><svg viewBox="0 24 600 218" width="100%" style="display:block;max-width:600px;margin:auto" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg"><rect width="600" height="250" rx="18" fill="#dcefe6"/><circle cx="525" cy="46" r="31" fill="#f3c969"/><path d="M0 186 Q110 133 238 185 T485 180 T650 169 V250 H0Z" fill="#78aa8e"/><path d="M0 220 Q160 168 326 215 T600 207 V250 H0Z" fill="#377e83"/><path d="M0 150 Q130 88 240 144 T470 132 T610 129 L610 169 Q503 132 460 153 T230 162 T0 173Z" fill="#577e6e"/><g fill="none" stroke="#355660" stroke-width="7"><path d="M80 165h300M98 161v-28h264v28M130 134v27m38-27v27m38-27v27m38-27v27m38-27v27m38-27v27"/><path d="M110 165v28m238-28v25"/></g></svg></div><figcaption><h2>市役所からのお知らせ</h2>__FEATURE__</figcaption></figure><section id="agenda"><h2>今日の予定</h2>__AGENDA__</section><p>__CAL__</p><details><summary>ほかのお知らせを読む</summary>__NEWS__</details><footer><p>市民による試験版</p><p>取得日時　__STAMP__（日本時間）</p></footer></main><script>
const iso = new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'});
const label = new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',year:'numeric',month:'long',day:'numeric',weekday:'short'});
let shown, loading=false;
function render(){
  const now=new Date(), day=iso.format(now), main=document.querySelector('main');
  const stale=main.dataset.date!==day;
  main.querySelector('header p').textContent=label.format(now);
  main.querySelector('#aged').hidden=!stale;
  for(const node of main.querySelectorAll('figure,details,#agenda')) node.hidden=stale;
  const notice=main.querySelector('template[data-day="'+day+'"]');
  main.querySelector('#alerts').replaceChildren(...(notice?[notice.content.cloneNode(true)]:[]));
  shown=day;
}
async function refresh(){
  render();
  if(loading)return;
  loading=true;
  try{
    const response=await fetch('https://raw.githubusercontent.com/ichirohns-jpg/ShikiConcierge-18/main/kyo-shiki/index.html',{cache:'no-store',signal:AbortSignal.timeout(15000)});
    if(!response.ok)return;
    const next=new DOMParser().parseFromString(await response.text(),'text/html').querySelector('main[data-date]');
    const current=document.querySelector('main');
    if(next?.querySelector('#alerts') && next.dataset.date===iso.format(new Date()) &&
       next.querySelector('footer').textContent>current.querySelector('footer').textContent){
      next.querySelector('details').open=current.querySelector('details').open;
      current.replaceWith(next);
    }
  }catch{}finally{loading=false;render()}
}
function midnight(){
  const day=86400000;
  setTimeout(()=>{refresh();midnight()},day-(Date.now()+9*3600000)%day+50);
}
refresh();midnight();
setInterval(()=>{if(shown!==iso.format(new Date()))refresh()},30000);
setInterval(()=>{if(!document.hidden)refresh()},600000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
window.addEventListener('pageshow',e=>{if(e.persisted)refresh()});
</script></html>"""
for key,value in {'ALERTS':notice(today),'TEMPLATES':templates,'FEATURE':news[0],'DATE':f'{now.year}年{now.month}月{now.day}日','DAY':'月火水木金土日'[now.weekday()],'ISO':now.date().isoformat(),'AGENDA':agenda,'CAL':anchor(calendar,'志木市の公式カレンダーを見る'),'NEWS':listing(news[1:]) if len(news)>1 else '<p>ほかのお知らせはありません。</p>','STAMP':now.strftime('%Y/%m/%d %H:%M')}.items():
    page = page.replace('__'+key+'__',value)
Path(__file__).with_name('index.html').write_text(page,encoding='utf-8')

