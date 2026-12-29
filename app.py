import json, os, secrets, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT=Path(__file__).parent
ROOMS={}; LOCK=threading.RLock()
QUESTIONS=[
('Куда собирался лететь Павлик в «Иронии судьбы»?','Москва|Киев|Ленинград|Вытрезвитель',2),
('🟢👹👸🫏','Халк|Шрек|Гринч|Красавица и чудовище',1),
('Что можно увидеть с закрытыми глазами, пока спишь?','Реальный номер такси за окном|Сон|Своё отражение в зеркале|Реальный остаток на карте без телефона',1),
('Какая фраза прозвучала в фильме «Иван Васильевич меняет профессию»?','Какая гадость эта ваша заливная рыба!|Шеф, всё пропало!|Оставь меня, старушка, я в печали!|Будем искать!',2),
('Кто из этих специалистов проводит вскрытия, даже если пациент уже точно не пожалуется?','Патологоанатом|Страховой агент|Инспектор по кадрам|Участковый терапевт',0),
('💎🚢🧊💔','Пираты Карибского моря|Послезавтра|Ледниковый период|Титаник',3),
('Что Матроскина возмутило в бутерброде дяди Фёдора?','Мало колбасы|Не поделился|Без молока|Колбаса сверху',3),
('Мужчина вымок под дождём без зонта и шапки. Ни один волос на его голове не намок. В чём подвох?','Он лысый|Он бежал|У него водостойкий шампунь|Он шёл задом наперёд',0),
('🏦💰🤡🦇','Джокер|Маска|Тёмный рыцарь|Одиннадцать друзей Оушена',2),
('Чем занимался Шурик в начале «Кавказской пленницы»?','Лечил туристов|Собирал фольклор|Расследовал кражу|Искал клад',1),
('Что у мужчины может стоять два часа подряд, даже когда он ничего для этого не делает?','Настроение|Авторитет|Самооценка|Машина в пробке',3),
('🦣🦥🐅❄️','Мадагаскар|Зверополис|Ледниковый период|Книга джунглей',2),
('Кем работал крокодил Гена?','Крокодилом в зоопарке|Музыкантом|Директором зоопарка|Грузчиком',0),
('На пешеходном светофоре появился зелёный человечек. Что делать, если собираешься на другую сторону?','Перестать пить|Убедиться в безопасности и перейти|Вызвать психиатра|Поздороваться',1),
('👮‍♂️👮🏿‍♂️🕶️👽🔫','Плохие парни|Трансформеры|Люди в чёрном|Охотники за привидениями',2),
('На какой вопрос бодрствующий человек не может честно ответить «да»?','Ты трезвый?|Ты счастлив?|Ты любишь работать?|Ты сейчас спишь?',3),
('Как звали крысу Шапокляк?','Наташка|Лариска|Машка|Людка',1),
('🧑‍🦲🚗💨👨‍👩‍👧‍👦','Форсаж|Перевозчик|Такси|Безумный Макс',0),
('Какой рукой лучше размешивать горячий чай?','Правой|Левой|Обеими|Лучше ложкой',3),
('За чем вечно гонялся Скрат в «Ледниковом периоде»?','За жёлудем|За кешью|За шишкой|За смыслом жизни',0),
('Сколько животных каждого вида Моисей взял на ковчег?','По два|Ни одного, ковчег был у Ноя|По одному|По четыре',1),
('🐀👨‍🍳🇫🇷','Том и Джерри|Мышиная охота|Рататуй|Приключения Десперо',2),
('Что станет с белой вороной, если она упадёт в Чёрное море?','Станет мокрой|Станет чёрной|Станет чайкой|Получит прописку в Сочи',0),
('Как звали ослика из советского мультфильма про Винни-Пуха?','Ну-Ну|Эх-Эх|Ой-Ой|Иа-Иа',3)]
MISSIONS="""Трижды за вечер скажи «Курлык» и невозмутимо продолжи разговор.
Трижды замри на пять секунд и скажи «Соединение восстановлено».
Дважды повернись к пустому месту и скажи «Я же просил тебя не вмешиваться».
Скажи трём разным гостям «Всё по плану». Не объясняй, что за план.
Три раза в разных разговорах вставь «В моей практике такое уже было».
Дважды объяви «Начинается установка обновления», закрой глаза на пять секунд и сообщи об успехе.
Посмотри на трёх разных гостей и каждому скажи «А ведь я тебя где-то видел…».
Спроси двух гостей с серьёзным лицом «Вы здесь с какой целью находитесь?».
Трижды ответь на бытовой вопрос «Спасибо за ваш вопрос, мы обязательно рассмотрим эту проблему».
Дважды после любого события произнеси «Странно, в прошлый раз всё было иначе».
Скажи трём разным гостям «Я раньше тоже был таким, как ты» и молча отойди.
Дважды посмотри на потолок, вздохни и скажи «Ну вот, опять началось».
Трижды перескажи чужую реплику почти дословно со словами «Для тех, кто не понял, перевожу».
Трижды произнеси «Я всё записываю» и задумчиво кивни.
Дважды спроси себя «А ты что думаешь?» и ответь другим голосом.
Трижды перед простым ответом скажи «Загрузка… 37 процентов… 86 процентов…».
Дважды после беседы объяви «Снято! А теперь давайте ещё один дубль».
Спроси двух гостей «Как вы оцениваете мою работу сегодня по десятибалльной шкале?».
Дважды посмотри на ладонь и произнеси «Раньше этого не было».
Трижды в ответ на обычную просьбу встань смирно и скажи «Так точно, товарищ командир!»""".splitlines()
PHOTOS="""Похищение инопланетянами. Пришельцы выбрали одного из вас. Остальные предлагают вместо него бытовую технику. Снимите переговоры в самый напряжённый момент.
Суровый русский балет. Работников автосервиса внезапно отправили в балет. Снимите афишу дебюта с нелепыми костюмами и изящными позами.
Мисс и мистер 1 января. Конкурс красоты среди переживших конец света. Корона, нелепый наряд и непоколебимая уверенность в себе.
Любовь всей жизни. Свадьба с пылесосом, шваброй или другим бытовым предметом. Родственники категорически против этого брака.
Звезда районного масштаба. Знаменитость в безумном наряде зашла за продуктами. Вокруг охрана, фанаты и назойливые папарацци.
Гравитация отключилась. Снимите невесомость с помощью поз на полу, лёгких предметов и необычного ракурса.
Кухонная мафия. Главарь держит поварёшку, бухгалтер считает макароны, телохранители вооружены прихватками. Сделайте семейный портрет банды.
Реклама для миллионеров. Рекламируйте премиальную туалетную бумагу. В кадре роскошная модель, личный ассистент и впечатлённые покупатели.""".splitlines()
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
DEFAULTS=[
('Эпоха технологий','Услышишь то, чего не услышат окружающие.','Наушники'),
('Финансовая независимость','Первый шаг к большому капиталу.','Копилка с мелочью'),
('Райское наслаждение','Почти отпуск на островах.','Шоколадки с кокосом'),
('Роскошный автомобиль','Пробег нулевой, бензин не нужен.','Игрушечная машина'),
('Неиссякаемая энергия','Спасёт, когда останется один процент.','Пауэрбанк'),
('Путешествие в Италию','Дорога туда идёт через кухню.','Спагетти и соус'),
('Собственная недвижимость','Без ипотеки и соседей.','Домик с 3D-принтера'),
('Ценная бумага','Пригодится даже при обвале биржи.','Туалетная бумага с бантом'),
('Автономное отопление','Два независимых контура.','Тёплые носки'),
('Эксклюзив ручной работы','С характером и переключателем.','Жорик'),
('Светлое будущее','Пригодится, когда всё погаснет.','Фонарик'),
('Секрет миллиардера','Содержимое лучше пересчитать.','Конверт с деньгами')]
def fail(msg): raise ValueError(msg)
def check(test,msg='Действие недоступно. Обновите страницу.'):
    if not test: fail(msg)
def token(): return secrets.token_urlsafe(24)
def create():
    check(len(ROOMS)<200,'Слишком много комнат.')
    code=str(secrets.randbelow(900000)+100000)
    while code in ROOMS: code=str(secrets.randbelow(900000)+100000)
    r=dict(code=code,host=token(),players={},round=None,seq=0,used=set(),deck=secrets.SystemRandom().sample(MISSIONS,10),tasks=secrets.SystemRandom().sample(TASKS,10),turns=[],auction=False,finished=False,current=None,sales=[],rev=0,limit=True,lots=[dict(id=i,title=a,hint=b,secret=c,price=10) for i,(a,b,c) in enumerate(DEFAULTS,1)],nextid=len(DEFAULTS)+1)
    ROOMS[code]=r
    return dict(code=code,token=r['host'])
def counts(r):return [sum(p['team']==i for p in r['players'].values()) for i in range(2)]
def state(r,t):
    host=t==r['host']; ps=r['players']; q=r['round']
    players=[{k:p[k] for k in ('id','name','team','balance','earned')} for p in ps.values()]
    scores=[sum(p['earned'] for p in players if p['team']==i) for i in range(2)]
    n=counts(r); diff=scores[0]*n[1]-scores[1]*n[0]
    d=dict(host=host,players=players,code=r['code'],scores=scores,counts=n,winner=None if not diff else int(diff<0),used=sorted(r['used']),started=bool(q) or r['auction'],auction=r['auction'],finished=r['finished'],sales=r['sales'],limit=r['limit'],rev=r['rev'],current=None,round=None)
    if host:
        d['missions']=[{k:p[k] for k in ('id','name','team','mission','done')} for p in ps.values()]
        d['lots']=r['lots']
    else:d['me']=ps[t]
    if r['current']:
        d['current']={k:r['current'][k] for k in ('id','title','hint','price')}
    if q and not r['auction']:
        v={k:q[k] for k in ('id','kind','index','closed','awards','target')}
        active=not q['target'] or q['target']['id']==ps.get(t,{}).get('id')
        v.update(prompt=q['prompt'] if active or host or q['closed'] else None,options=q['options'],eligible=active and not host,answered=t in q['answers'],remaining=max(0,int(q['end']-time.time()+.999)))
        if t in q['answers']:v['my_answer']=q['answers'][t]
        if host and q['kind'] in ('vote','quiz'):
            v['response_status']=[dict(name=p['name'],team=p['team'],answered=k in q['answers']) for k,p in ps.items()]
        if q['closed']:
            if q['kind']=='quiz':
                v.update(correct=q['correct'],right=sum(a==q['correct'] for a in q['answers'].values()))
                if host:
                    for row,k in zip(v['response_status'],ps):row['right']=q['answers'].get(k)==q['correct']
            if q['kind']=='vote':v['results']=[dict(label=o['label'],count=list(q['answers'].values()).count(o['value'])) for o in q['options']]
        d['round']=v
    return d
def earn(p,n):
    p['balance']+=n; p['earned']+=n
def finish(r):
    q=r['round']
    if q['closed']:return
    q['closed']=True
    if q['kind']=='quiz':
        for t,a in q['answers'].items():
            if a==q['correct']:earn(r['players'][t],10)
def trade(r,data,a):
    check(data.get('rev')==r['rev'],'Список изменился. Повторите действие.')
    lots=r['lots']; current=r['current']; sales=r['sales']; ps=list(r['players'].values())
    lot=next((x for x in lots if x['id']==data.get('lot')),None)
    sold={s['lot'] for s in sales}
    if a in ('edit','delete','open'):
        check(lot and lot['id'] not in sold and lot!=current,'Коробка уже открыта или продана.')
    if a in ('add','edit'):
        price=data.get('price'); title=str(data.get('title','')).strip()
        check(title and len(title)<=80 and type(price)==int and 0<=price<=9999,'Укажите название и целую стартовую цену от 0 до 9999.')
        if a=='add':
            check(len(lots)<50,'Максимум 50 лотов.')
            lot={'id':r['nextid']};r['nextid']+=1;lots.append(lot)
        lot.update(title=title,price=price,hint=str(data.get('hint',''))[:240],secret=str(data.get('secret',''))[:240])
    elif a=='delete':lots.remove(lot)
    elif a=='limit':r['limit']=not r['limit']
    else:
        check(r['auction'])
        if a=='open':
            check(not current);r['current']=lot
        elif a=='skip':
            check(current and current==lot);r['current']=None;lots.remove(lot);lots.append(lot)
        elif a=='sell':
            check(current and current==lot and lot['id'] not in sold)
            p=next((p for p in ps if p['id']==data.get('player')),None); n=data.get('amount')
            check(p and type(n)==int and 0<=n<=p['balance'],'Проверьте цену и баланс покупателя.')
            bought={x['player'] for x in sales}
            check(not r['limit'] or len(bought)==len(ps) or p['id'] not in bought,'Этот игрок уже купил подарок. Сначала дайте шанс остальным.')
            check(n>=lot['price'] or (n==0 and p['balance']==0),'Цена ниже стартовой.')
            p['balance']-=n;sales.append(dict(player=p['id'],name=p['name'],lot=lot['id'],title=lot['title'],amount=n));r['current']=None
        elif a=='undo':
            check(sales and not current,'Сначала закройте текущие торги.')
            sale=sales.pop();next(p for p in ps if p['id']==sale['player'])['balance']+=sale['amount']
            r['current']=next(x for x in lots if x['id']==sale['lot'])
        elif a=='end':
            check(not current,'Продайте или пропустите лот.');r['finished']=True
        else:fail('Неизвестная команда.')
    r['rev']+=1
def dispatch(data):
    a=data.get('action')
    if a=='create':return create()
    r=ROOMS.get(str(data.get('code','')));check(r,'Комната не найдена. Создайте новую.')
    t=data.get('token','');ps=r['players'];q=r['round'];host=t==r['host']
    if a=='join':
        check(not q and not r['auction'],'Игра уже началась.')
        name=str(data.get('name','')).strip()[:24]
        check(name and len(ps)<10 and all(p['name'].casefold()!=name.casefold() for p in ps.values()),'Проверьте имя и количество игроков.')
        c=counts(r);t=token();ps[t]=dict(id=secrets.token_hex(5),name=name,team=int(c[0]>c[1]),balance=0,earned=0,mission=r['deck'][len(ps)],done=False)
        return dict(code=r['code'],token=t)
    check(host or t in ps,'Нет доступа к комнате.')
    if q and not q['closed'] and time.time()>=q['end']:finish(r)
    if a=='state':return state(r,t)
    check(not r['finished'],'Игра завершена.')
    if a=='answer':
        check(not host and not r['auction'] and q and not q['closed'] and q['id']==data.get('round') and t not in q['answers'],'Ответ уже принят или время вышло.')
        ans=data.get('answer');check(any(type(ans)==type(o['value']) and ans==o['value'] for o in q['options']))
        q['answers'][t]=ans
        if len(q['answers'])==len(ps):finish(r)
        return state(r,t)
    check(host,'Только для ведущего.')
    p=next((p for p in ps.values() if p['id']==data.get('player')),None)
    if a in ('edit','delete','add','limit','open','skip','sell','undo','end'):trade(r,data,a)
    elif r['auction']:fail('Торги начались, счёт зафиксирован.')
    elif a in ('shuffle','team'):
        check(not q)
        if a=='team':check(p);p['team']=1-p['team']
        else:
            group=list(ps.values());secrets.SystemRandom().shuffle(group)
            for i,x in enumerate(group):x['team']=i%2
    elif a=='mission':
        check(q and p and not p['done'],'Миссия уже засчитана или игра не началась.')
        p['done']=True;earn(p,30)
    elif a=='close':
        check(q and q['id']==data.get('round'));finish(r)
    elif a=='score':
        i=data.get('team');n=data.get('amount')
        check(q and q['closed'] and data.get('round')==q['id'] and type(i)==int and i in q['required'] and str(i) not in q['awards'])
        check(type(n)==int and n in (0,10,30));q['awards'][str(i)]=n
        for x in ps.values():
            if x['team']==i and (not q['target'] or x['id']==q['target']['id']):earn(x,n)
    elif a=='start':
        c=counts(r);check(min(c)>0 and abs(c[0]-c[1])<=1,'Нужны две примерно равные команды.')
        check(not q or (q['closed'] and len(q['awards'])==len(q['required'])),'Сначала завершите и оцените раунд.')
        kind=data.get('kind');i=data.get('index',0)
        if kind=='auction':
            r['auction']=True;return state(r,t)
        check(type(i)==int and 0<=i<dict(quiz=24,photo=8,wheel=len(ps),vote=6).get(kind,0) and (kind,i) not in r['used'],'Раунд недоступен или уже сыгран.')
        opts=[];correct=None;who=None;required=[]
        if kind=='quiz':
            prompt,labels,correct=QUESTIONS[i];opts=[dict(value=j,label=v) for j,v in enumerate(labels.split('|'))]
        elif kind=='vote':
            prompt=VOTES[i];opts=[dict(value=x['id'],label=x['name']) for x in ps.values()]
        elif kind=='photo':prompt=PHOTOS[i];required=[0,1]
        else:
            if not r['turns']:
                pools=[[x for x in ps.values() if x['team']==k] for k in range(2)]
                for group in pools:secrets.SystemRandom().shuffle(group)
                pools.sort(key=len,reverse=True)
                r['turns']=[group[j] for j in range(max(c)) for group in pools if j<len(group)]
            who={k:r['turns'][i][k] for k in ('id','name','team')};required=[who['team']];prompt=r['tasks'][i]
        r['seq']+=1;r['used'].add((kind,i))
        r['round']=dict(id=r['seq'],kind=kind,index=i,answers={},correct=correct,options=opts,prompt=prompt,closed=False,target=who,required=required,awards={},end=time.time()+(120 if kind=='photo' else 60))
    else:fail('Неизвестная команда.')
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
