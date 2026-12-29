import json, os, secrets, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT=Path(__file__).parent
ROOMS={}; LOCK=threading.RLock()
QUESTIONS=[('🧠 Разминка с подвохом',
  'Блокнот и ручка вместе стоят 110 рублей. Блокнот на 100 рублей дороже ручки. Сколько стоит ручка?',
  ['10 рублей', '5 рублей', '15 рублей', '1 рубль'],
  1),
 ('🎬 Кинодетектив',
  'В каком фильме герой зарабатывает тем, что проникает в сны других людей?',
  ['Интерстеллар', 'Мементо', 'Остров проклятых', 'Начало'],
  3),
 ('🔧 Техническая смекалка',
  'Как называется инструмент, которым проверяют наружный и внутренний диаметр детали, а также глубину '
  'отверстия?',
  ['Штангенциркуль', 'Микрометр', 'Угольник', 'Щуп'],
  0),
 ('🧠 Логика',
  'В ящике лежат носки только двух цветов. Сколько носков нужно достать вслепую, чтобы гарантированно '
  'получить два одного цвета?',
  ['2', '4', '3', '5'],
  2),
 ('🎬 Угадай фильм', '🦈🏖️🚤', ['Челюсти', 'Пляж', 'Титаник', 'Пираты Карибского моря'], 0),
 ('🍽️ Кухонный детектив',
  'Какой основной ингредиент классического гуакамоле?',
  ['Огурец', 'Кабачок', 'Авокадо', 'Шпинат'],
  2),
 ('🧠 Подвох',
  'Врач дал три таблетки и велел принимать по одной каждые полчаса. Первую приняли сразу. Через сколько '
  'времени будут приняты все три?',
  ['30 минут', '90 минут', '2 часа', '60 минут'],
  3),
 ('🎲 Азарт и математика',
  'У обычного шестигранного кубика противоположные грани в сумме дают 7. Что находится напротив пятёрки?',
  ['3', '2', '1', '4'],
  1),
 ('🎬 Угадай фильм', '🏝️🏐📦', ['Пляж', 'Изгой', 'Терминал', 'Робинзон Крузо'], 1),
 ('🌍 Кругозор',
  'Какой океан разделяет Африку и Южную Америку?',
  ['Индийский', 'Тихий', 'Северный Ледовитый', 'Атлантический'],
  3),
 ('🧠 Ловушка',
  'У бабушки четыре дочери. У каждой дочери один и тот же родной брат. Сколько всего детей у бабушки?',
  ['4', '8', '5', '6'],
  2),
 ('🎭 Вспомни классику',
  'Как зовут героя романа, который сражался с ветряными мельницами?',
  ['Дон Кихот', 'Робинзон Крузо', 'Гулливер', 'Д’Артаньян'],
  0),
 ('🎬 Угадай фильм',
  '🦖🧬🏝️',
  ['Годзилла', 'Кинг-Конг', 'Путешествие к центру Земли', 'Парк юрского периода'],
  3),
 ('🧠 Логика после застолья',
  'По кругу сидят 8 человек. Каждый чокнулся бокалом ровно один раз с каждым из остальных. Сколько всего '
  'было таких пар?',
  ['56', '28', '16', '32'],
  1),
 ('🧪 Наука за столом',
  'Какой газ выделяется в пузырьках газированной воды?',
  ['Углекислый газ', 'Гелий', 'Кислород', 'Азот'],
  0),
 ('🧠 Финальная головоломка',
  'На парковке 20 автомобилей и мотоциклов. Всего у них 56 колёс (запасные не считаем). Сколько автомобилей?',
  ['12','6','8','10'],
  2)]
MISSIONS=['Добейся, чтобы три разных гостя без прямой подсказки сказали «это незаконно». Обсуждать реальные нарушения '
 'не нужно — можно придумать абсурдную ситуацию.',
 'Уговори двух гостей назвать по одному вымышленному пункту правил поведения на Луне.',
 'Собери у трёх гостей автографы на обычной салфетке, представив её как памятный документ будущего музея.',
 'Добейся, чтобы два человека независимо друг от друга назвали тебя «профессором» без прямой просьбы назвать '
 'тебя так.',
 'Уговори минимум трёх гостей придумать названия для трёх воображаемых космических кораблей.',
 'Организуй мини-церемонию открытия обычной пачки печенья: пусть два гостя добровольно сыграют почётных '
 'участников.',
 'В трёх разных разговорах добейся, чтобы собеседник самостоятельно назвал любой город.',
 'Уговори двух гостей добровольно позировать для фотографии как исполнители секретной дипломатической '
 'миссии.',
 'Добейся, чтобы два разных гостя самостоятельно сказали «гениально», не предлагая повторить слово.',
 'Уговори троих гостей придумать по одному правилу вымышленного государства, в котором запрещено скучать.']
PHOTOS=['Музей провалов. Превратите обычный бытовой предмет в бесценный экспонат. Один — статуя, другой — '
 'экскурсовод, остальные — потрясённые посетители.',
 'Похищение последнего дивана. Снимите кадр из абсурдного детектива: диван под подозрением, тапочки — улика, '
 'свидетели изображают полнейшее недоумение. Ничего тяжёлого не переносите.',
 'Побег из понедельника. Сделайте постер фильма про людей, пытающихся сбежать от будильника. Один герой '
 'изображает часы, остальные — команду спасателей.',
 'Межгалактический техосмотр. С помощью подушек и бумаги изобразите космический аппарат, который не прошёл '
 'проверку из-за одной перегоревшей лампочки.',
 'Суд над носком. Устройте фотопостановку судебного заседания: один носок обвиняется в исчезновении второго. '
 'Судья, адвокат и свидетели должны выглядеть максимально серьёзно.',
 'Премия за величайшее изобретение. Изобретите бесполезный предмет из безопасного реквизита и запечатлейте '
 'вручение великой награды его создателю.',
 'Секретное общество чайников. Снимите торжественное посвящение нового члена клуба. Используйте пустые чашки '
 'и бумажные знаки отличия, без горячей воды.',
 'Катастрофа в магазине будущего. Покупатель пытается оплатить покупку улыбкой, кассир не верит, а охранник '
 'требует объяснить технологию. Сделайте один абсурдный кадр.']
TASKS=['Объясни инопланетянину, зачем люди гладят одежду, не используя слова «утюг» и «ткань».',
 'Сыграй экскурсовода по музею обычных тапочек: назови три экспоната и их вымышленную историю.',
 'За минуту придумай пять необычных способов использовать пустую коробку, не повторяясь.',
 'Изобрази три предмета домашнего обихода без звуков. Пусть зрители угадают их.',
 'Произнеси официальную речь президента вымышленной Республики Дивании.',
 'Убедительно объясни, почему твой будильник заслуживает увольнения. Назови минимум три причины.',
 'Придумай название, девиз и три функции вымышленного робота для новогодней вечеринки.',
 'Покажи эмоциями, без слов, три ситуации: нашёл деньги в кармане, увидел цену в магазине, вспомнил домашние '
 'дела.',
 'Проведи мини-лекцию о принципе работы воображаемого двигателя на силе лени.',
 'За минуту сочини короткую абсурдную историю со словами «пылесос», «дипломат», «пингвин» и «квитанция».',
 'Сыграй покупателя и продавца одновременно: один пытается купить невидимый зонт, а второй объясняет его '
 'преимущества.',
 'Произнеси три разные фразы так, словно ты объявляешь результаты космической олимпиады.']
VOTES=['Кто первым откроет секретный клуб любителей поспать?',
 'Кто лучше всех сыграл бы строгого инспектора по качеству мандаринов?',
 'Кто мог бы написать бестселлер о том, как ничего не делать?',
 'Кто быстрее всех придумает отговорку для будильника?',
 'Кто убедительнее всех объяснит инопланетянам, зачем существует очередь?',
 'Кто лучше всего справится с ролью ведущего новостей из параллельной вселенной?']
LOTS=['Мечта миллионера','Новейшие технологии','Путешествие в Италию','Зимний комфорт','Источник энергии','Главный джекпот']

TEAM_NAMES=['⛄ Снеговики','🦌 Олени']
PRIZES=['Большой новогодний бокс: сладости и закуски на всю команду, плюс кубок победителей.','Малый новогодний бокс: сладости на всю команду и почётное звание «Гроза снеговиков».']
def fail(msg): raise ValueError(msg)
def token(): return secrets.token_urlsafe(24)
def create():
    if len(ROOMS)>=200: fail('Слишком много комнат. Попробуйте позже.')
    while True:
        code=str(secrets.randbelow(900000)+100000)
        if code not in ROOMS: break
    r={'code':code,'host':token(),'players':{},'round':None,'seq':0,'mission_done':set(),'wheel_used':set(),'scores':[0,0],'turn':0,'cursor':[0,0],'started':False,'finished':False,'used':set(),'mission_paid':[0,0]}; ROOMS[code]=r; return r

def counts(r): return [sum(p['team']==i for p in r['players'].values()) for i in range(2)]
def roster(r): return [{k:p[k] for k in ('id','name','team')} for p in r['players'].values()]
def result(r):
    a,b=r['scores']; winner=0 if a>b else 1 if b>a else None
    return {'winner':winner,'prizes':PRIZES,'tie':winner is None}
def state(r,t):
    host=t==r['host']; p=r['players'].get(t)
    if not host and not p: fail('Войдите в комнату заново.')
    d={'code':r['code'],'host':host,'me':None if host else {**{k:p[k] for k in ('id','name','team','mission')},'mission_done':t in r['mission_done']},'players':roster(r),'scores':r['scores'],'started':r['started'],'finished':r['finished'],'mission_limit':min(counts(r)),'mission_paid':r['mission_paid'],'round':None,'result':result(r) if r['finished'] else None,'used':[list(x) for x in sorted(r['used'])]}
    if host: d['missions']=[{'id':v['id'],'name':v['name'],'team':v['team'],'mission':v['mission'],'done':k in r['mission_done']} for k,v in r['players'].items()]
    q=r['round']
    if q:
        active=q['target'] is None or t==q['target']; visible=host or active or q['closed']
        v={k:q[k] for k in ('id','kind','title','index','closed','duration','awards')}; v.update({'prompt':q['prompt'] if visible else None,'options':q['options'] if visible else [],'eligible':not host and active,'target':None if q['target'] is None else {k:r['players'][q['target']][k] for k in ('id','name','team')},'answered':t in q['answers'],'count':len(q['answers']),'total':1 if q['target'] else len(r['players']),'remaining':max(0,int(q['end']-time.time()+.999)) if q['end'] else None})
        if host and q['kind'] in ('quiz','vote'):
            expected=[q['target']] if q['target'] is not None else list(r['players'])
            v['response_status']=[{'id':r['players'][k]['id'],'name':r['players'][k]['name'],'team':r['players'][k]['team'],'answered':k in q['answers']} for k in expected]
        if not host and t in q['answers']: v['my_answer']=q['answers'][t]
        if q['closed']:
            if q['kind']=='quiz': v['correct']=q['correct']; v['earned']=q['earned']
            if q['kind']=='vote': v['results']=[{'label':o['label'],'count':list(q['answers'].values()).count(o['value'])} for o in q['options']]
        d['round']=v
    return d

def finish(r):
    q=r['round']
    if not q or q['closed']: return
    q['closed']=True
    if q['kind']=='quiz':
        t=q['target']; earned=10 if q['answers'].get(t)==q['correct'] else 0
        r['scores'][r['players'][t]['team']]+=earned; q['earned']=earned

def target(r):
    team=r['turn']%2; pool=[k for k,p in r['players'].items() if p['team']==team]; t=pool[r['cursor'][team]%len(pool)]; r['cursor'][team]+=1; r['turn']+=1; return t

def missing(q):
    if not q or q['kind'] not in ('photo','wheel'): return []
    return [i for i in q['required'] if str(i) not in q['awards']]

def dispatch(data):
    action=data.get('action'); t=data.get('token',''); code=str(data.get('code',''))
    if action=='create':
        r=create(); return {'code':r['code'],'token':r['host']}
    r=ROOMS.get(code)
    if not r: fail('Комната не найдена. Попросите ведущего создать новую.')
    if action=='join':
        if r['started']: fail('Игра уже началась. Новые участники не принимаются.')
        name=str(data.get('name','')).strip()[:24]
        if not name: fail('Введите имя.')
        if len(r['players'])>=10: fail('Комната заполнена (10 игроков).')
        if any(p['name'].casefold()==name.casefold() for p in r['players'].values()): fail('Это имя уже занято.')
        t=token(); n=len(r['players']); c=counts(r); r['players'][t]={'id':secrets.token_hex(5),'name':name,'team':0 if c[0]<=c[1] else 1,'mission':MISSIONS[n]}; return {'code':code,'token':t}
    host=t==r['host']; p=r['players'].get(t)
    if not host and not p: fail('Нет доступа к комнате.')
    q=r['round']
    if q and not q['closed'] and q['end'] and time.time()>=q['end']: finish(r)
    if action=='state': return state(r,t)
    if r['finished']: fail('Игра завершена. Итоговый счёт зафиксирован.')
    if action=='answer':
        if host or not q or q['closed'] or q['kind'] not in ('quiz','vote') or data.get('round')!=q['id']: fail('Этот вопрос уже недоступен.')
        if q['target'] and t!=q['target']: fail('Этот вопрос предназначен другому игроку.')
        if t in q['answers']: fail('Ответ уже принят.')
        a=data.get('answer')
        if a not in [o['value'] for o in q['options']]: fail('Неверный вариант.')
        q['answers'][t]=a
        if len(q['answers'])==(1 if q['target'] else len(r['players'])): finish(r)
    elif host:
        if action=='shuffle':
            if r['started']: fail('Составы уже зафиксированы.')
            keys=list(r['players']); secrets.SystemRandom().shuffle(keys)
            for i,k in enumerate(keys): r['players'][k]['team']=i%2
        elif action=='team':
            if r['started']: fail('Составы уже зафиксированы.')
            v=next((v for v in r['players'].values() if v['id']==data.get('player')),None)
            if not v: fail('Игрок не найден.')
            v['team']=1-v['team']
        elif action=='start':
            kind=data.get('kind'); idx=int(data.get('index',0)); opts=[]; correct=None; duration=0; who=None; required=[]
            if min(counts(r))<1 or abs(counts(r)[0]-counts(r)[1])>1: fail('Нужны две команды примерно одинакового размера.')
            if q and not q['closed']: fail('Сначала завершите текущий раунд.')
            if missing(q): fail('Сначала оцените задание каждой участвующей команды (можно поставить 0).')
            limits={'quiz':len(QUESTIONS),'photo':len(PHOTOS),'wheel':6,'vote':len(VOTES),'final':1}
            if kind not in limits or not 0<=idx<limits[kind]: fail('Неизвестный раунд.')
            if (kind,idx) in r['used']: fail('Этот раунд уже был сыгран.')
            if kind=='quiz':
                title,prompt,labels,correct=QUESTIONS[idx]; opts=[{'label':o,'value':i} for i,o in enumerate(labels)]; duration=60; who=target(r)
            elif kind=='vote':
                title='😂 Кто из нас?'; prompt=VOTES[idx]; opts=[{'label':v['name'],'value':v['id']} for v in r['players'].values()]; duration=60
            elif kind=='photo': title='📸 Фотобитва'; prompt=PHOTOS[idx]; duration=120; required=[0,1]
            elif kind=='wheel':
                title='🎡 Колесо безумия'; prompt=secrets.choice([task for task in TASKS if task not in r['wheel_used']]); r['wheel_used'].add(prompt); duration=60; who=target(r); required=[r['players'][who]['team']]
            else: title='🏆 Итоги игры'; prompt='С Новым годом!'; r['finished']=True
            r['started']=True; r['used'].add((kind,idx)); r['seq']+=1; r['round']={'id':r['seq'],'kind':kind,'index':idx,'title':title,'prompt':prompt,'options':opts,'correct':correct,'answers':{},'closed':kind=='final','end':time.time()+duration if duration else None,'duration':duration,'target':who,'required':required,'awards':{},'earned':0}
        elif action=='close':
            if not q or data.get('round')!=q['id']: fail('Раунд уже изменился.')
            finish(r)
        elif action=='score':
            team=data.get('team'); amount=data.get('amount')
            if not q or data.get('round')!=q['id'] or not q['closed'] or q['kind'] not in ('photo','wheel'): fail('Сначала завершите творческое задание.')
            if type(team) is not int or team not in q['required']: fail('Эта команда не участвует в задании.')
            if type(amount) is not int or amount not in (0,10,30): fail('Допустимые начисления: 0, +10 или +30 монет.')
            if str(team) in q['awards']: fail('Команда уже получила оценку за это задание.')
            q['awards'][str(team)]=amount; r['scores'][team]+=amount
        elif action=='mission':
            if not r['started']: fail('Сначала начните игру.')
            pair=next(((k,v) for k,v in r['players'].items() if v['id']==data.get('player')),None)
            if not pair: fail('Игрок не найден.')
            k,v=pair; team=v['team']
            if k in r['mission_done']: fail('Миссия уже засчитана.')
            r['mission_done'].add(k)
            if r['mission_paid'][team]<min(counts(r)): r['mission_paid'][team]+=1; r['scores'][team]+=30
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
