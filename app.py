import json, os, secrets, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT=Path(__file__).parent
ROOMS={}; LOCK=threading.RLock()
QUESTIONS=[
('🎬 Угадай фильм','👦🏠🎄🪤',['Один дома','Гринч','Гарри Поттер','Шрек'],0),
('🎬 Угадай мультфильм','🧊👸⛄',['Рапунцель','Холодное сердце','Моана','Золушка'],1),
('🕹 Битва поколений','Что такое крипер в Minecraft?',['Мирный кот','Взрывающийся моб','Кирка','Вид брони'],1),
('📼 Битва поколений','Для чего нужна была дискета?',['Слушать радио','Хранить данные','Мерить время','Звонить'],1),
('🎬 Угадай мультфильм','🐀👨‍🍳🍲',['Рататуй','Шрек','Мадагаскар','ВАЛЛ-И'],0),
('🎄 Новогодний вопрос','Сколько месяцев имеют 28 дней?',['1','2','6','12'],3),
('🎄 Новогодний вопрос','Как зовут внучку Деда Мороза?',['Снежинка','Снегурочка','Метелица','Эльза'],1),
('🕹 Битва поколений','Как называется валюта Roblox?',['Робуксы','Биткоины','Алмазы','Криперы'],0),
('🎬 Угадай фильм','🟢👹👸🐴',['Халк','Гринч','Шрек','Тролли'],2),
('🧠 На смекалку','Что становится мокрым, пока сушит?',['Снег','Полотенце','Фен','Солнце'],1),
('🎬 Угадай мультфильм','🐼🥋',['Кунг-фу Панда','Король Лев','Рататуй','Моана'],0),
('🎄 Новогодний вопрос','Какой месяц начинает новый год?',['Декабрь','Февраль','Март','Январь'],3),
]
MISSIONS=['Заставь троих гостей произнести слово «пингвин».','Уговори двух гостей станцевать с тобой.','Сделай смешное селфи с двумя согласными гостями.','Уговори взрослого изобразить кота.','Вставь слово «картошка» в три разговора.','Уговори компанию одновременно похлопать.','Попроси двух гостей придумать тебе смешное прозвище.','Уговори гостя спеть строчку новогодней песни.','Уговори двух гостей одновременно показать большой палец.','Уговори гостя дать тебе пять три раза за вечер.']
PHOTOS=['Дед Мороз застрял в лифте','Инопланетяне впервые увидели оливье','Обложка альбома рок-группы','Семья супергероев на выходных']
TASKS=['Изобрази пингвина без слов','Станцуй как робот','Произнеси трижды: Шла Саша по шоссе','Рассмеши другого игрока без прикосновений','Изобрази Деда Мороза, который потерял подарки','Спой строчку новогодней песни','Придумай смешную рекламу мандарина','Изобрази животное, чтобы другие угадали']
VOTES=['Кто лучше всех переживёт зомби-апокалипсис?','Кто мог бы стать капитаном космического корабля?','Кто лучше всех сыграет Деда Мороза или Снегурочку?','Кто придумает самый необычный новогодний костюм?']
LOTS=['Мечта миллионера','Новейшие технологии','Путешествие в Италию','Зимний комфорт','Источник энергии','Главный джекпот']

def fail(msg): raise ValueError(msg)
def token(): return secrets.token_urlsafe(24)
def create():
    if len(ROOMS)>=200: fail('Слишком много комнат. Попробуйте позже.')
    while True:
        code=str(secrets.randbelow(900000)+100000)
        if code not in ROOMS: break
    r={'code':code,'host':token(),'players':{},'round':None,'seq':0,'mission_done':set(),'auction_sold':[]}; ROOMS[code]=r; return r

def playerlist(r): return [{'id':k,'name':p['name'],'score':p['score'],'team':p['team']} for k,p in r['players'].items()]
def state(r,t):
    host=t==r['host']; p=r['players'].get(t)
    if not host and not p: fail('Войдите в комнату заново.')
    d={'code':r['code'],'host':host,'me':None if host else {'id':p['id'],'name':p['name'],'score':p['score'],'mission':p['mission'],'mission_done':t in r['mission_done'],'team':p['team']},'players':[{'id':v['id'],'name':v['name'],'score':v['score'],'team':v['team']} for v in r['players'].values()],'round':None,'sold':r['auction_sold']}
    if host:
        d['missions']=[{'id':v['id'],'name':v['name'],'mission':v['mission'],'done':k in r['mission_done']} for k,v in r['players'].items()]
    q=r['round']
    if q:
        v={k:q[k] for k in ('id','kind','title','prompt','options','end','closed')}; v['answered']=t in q['answers']; v['count']=len(q['answers']); v['total']=len(r['players']); v['remaining']=max(0,int(q['end']-time.time()+.999)) if q['end'] else None
        if not host and t in q['answers']: v['my_answer']=q['answers'][t]
        if q['closed']:
            if q['kind']=='quiz': v['correct']=q['correct']
            if q['kind']=='vote': v['results']=[{'label':o['label'],'count':list(q['answers'].values()).count(o['value'])} for o in q['options']]
        d['round']=v
    return d

def finish(r):
    q=r['round']
    if not q or q['closed']: return
    q['closed']=True
    if q['kind']=='quiz':
        for t,a in q['answers'].items():
            if a==q['correct'] and t in r['players']: r['players'][t]['score']+=10

def dispatch(data):
    action=data.get('action'); t=data.get('token',''); code=str(data.get('code',''))
    if action=='create':
        r=create(); return {'code':r['code'],'token':r['host']}
    r=ROOMS.get(code)
    if not r: fail('Комната не найдена. Попросите ведущего создать новую.')
    if action=='join':
        name=str(data.get('name','')).strip()[:24]
        if not name: fail('Введите имя.')
        if len(r['players'])>=10: fail('Комната заполнена (10 игроков).')
        if any(p['name'].casefold()==name.casefold() for p in r['players'].values()): fail('Это имя уже занято.')
        t=token(); n=len(r['players']); r['players'][t]={'id':secrets.token_hex(5),'name':name,'score':0,'team':n%2,'mission':MISSIONS[n]}; return {'code':code,'token':t}
    host=t==r['host']; p=r['players'].get(t)
    if not host and not p: fail('Нет доступа к комнате.')
    q=r['round']
    if q and not q['closed'] and q['end'] and time.time()>=q['end']: finish(r)
    if action=='state': return state(r,t)
    if action=='answer':
        if host or not q or q['closed'] or q['kind'] not in ('quiz','vote') or data.get('round')!=q['id']: fail('Этот вопрос уже недоступен.')
        if t in q['answers']: fail('Ответ уже принят.')
        a=data.get('answer')
        if a not in [o['value'] for o in q['options']]: fail('Неверный вариант.')
        q['answers'][t]=a
        if len(q['answers'])==len(r['players']): finish(r)
    elif host:
        if action=='start':
            finish(r); kind=data.get('kind'); idx=int(data.get('index',0)); opts=[]; correct=None; duration=0
            if kind=='quiz':
                title,prompt,labels,correct=QUESTIONS[idx%len(QUESTIONS)]; opts=[{'label':o,'value':i} for i,o in enumerate(labels)]; duration=60
            elif kind=='vote':
                title='😂 Кто из нас?'; prompt=VOTES[idx%len(VOTES)]; opts=[{'label':v['name'],'value':v['id']} for v in r['players'].values()]; duration=60
            elif kind=='photo': title='📸 Фотобитва'; prompt=PHOTOS[idx%len(PHOTOS)]; duration=60
            elif kind=='wheel': title='🎡 Колесо безумия'; prompt=secrets.choice(TASKS); duration=60
            elif kind=='auction': title='🎁 Аукцион'; prompt=LOTS[idx%len(LOTS)]
            elif kind=='final': title='🏆 Итоги игры'; prompt='С Новым годом!'
            else: fail('Неизвестный раунд.')
            r['seq']+=1; r['round']={'id':r['seq'],'kind':kind,'title':title,'prompt':prompt,'options':opts,'correct':correct,'answers':{},'closed':False,'end':time.time()+duration if duration else None}
        elif action=='close': finish(r)
        elif action in ('score','mission','sell','team'):
            pair=next(((k,v) for k,v in r['players'].items() if v['id']==data.get('player')),None)
            if not pair: fail('Игрок не найден.')
            k,v=pair
            if action=='score':
                amount=data.get('amount')
                if type(amount) is not int or amount not in (0,10,30): fail('Допустимые начисления: 0, +10 или +30 монет.')
                v['score']+=amount
            elif action=='team': v['team']=1-v['team']
            elif action=='mission':
                if k in r['mission_done']: fail('Миссия уже засчитана.')
                r['mission_done'].add(k); v['score']+=30
            elif action=='sell':
                if not q or q['kind']!='auction' or q['closed']: fail('Сначала откройте лот.')
                amount=int(data.get('amount',0))
                if amount<0 or amount>v['score']: fail('Недостаточно монет или неверная ставка.')
                if q['prompt'] in [s['lot'] for s in r['auction_sold']]: fail('Лот уже продан.')
                v['score']-=amount; r['auction_sold'].append({'lot':q['prompt'],'name':v['name'],'price':amount}); finish(r)
        else: fail('Неизвестное действие.')
    else: fail('Действие доступно только ведущему.')
    return state(r,t)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlparse(self.path).path not in ('/','/health'): self.send_error(404); return
        if self.path=='/health': body=b'OK'; content='text/plain'
        else: body=(ROOT/'index.html').read_bytes(); content='text/html; charset=utf-8'
        self.send_response(200); self.send_header('Content-Type',content); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        if self.path!='/api': self.send_error(404); return
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<16000: fail('Некорректный запрос.')
            data=json.loads(self.rfile.read(n))
            with LOCK: result=dispatch(data)
            status=200
        except (ValueError,TypeError,KeyError,AttributeError) as e: result={'error':str(e)}; status=400
        body=json.dumps(result,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,*a): pass

if __name__=='__main__':
    port=int(os.environ.get('PORT','8000')); print(f'Operation 00:00: http://localhost:{port}',flush=True); ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
