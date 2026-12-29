import json, os, secrets, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT=Path(__file__).parent
ROOMS={}; LOCK=threading.RLock()
QUESTIONS=[
('На групповом фото Лена стоит левее Оли, а Игорь правее Лены, но левее Оли. Телефон отразил снимок слева направо. Кто теперь левее всех из этой троицы?', 'Лена|Игорь|Оля|Без фото не понять', 2),
('🐉🏰👸🫏🧅','Как приручить дракона|Шрек|Рапунцель|Храбрая сердцем',1),
('Ведущий разложил карточки по кругу. Сразу по часовой стрелке за ёлкой идёт звезда, за звездой — шар, за шаром — олень, за оленем — ёлка. От шара пошли против часовой стрелки. Что встретится перед оленем?', 'Звезда|Шар|Олень|Ёлка', 3),
('В «Иронии судьбы» Женя своим московским ключом открыл чужую квартиру в Ленинграде. А кто первым обнаружил Женю спящим в этой квартире?', 'Надя|Ипполит|Павлик|Мама Нади', 0),
('На трёх коробках написано «Конфеты», «Носки» и «Смесь». В одной только конфеты, в другой только носки, в третьей и то и другое. Все надписи неверны. Откуда достать один предмет вслепую, чтобы определить содержимое всех трёх?', 'Из «Конфет»|Из «Смеси»|Из «Носков»|Из любой', 1),
('🎻🧊🚪💎🌊','Посейдон|Жизнь Пи|В сердце моря|Титаник',3),
('В «Простоквашино» Шарик решил сменить обычную охоту на фотоохоту. Зачем после удачного кадра ему всё равно пришлось бы бегать за зайцем?', 'Забрать вспышку|Снять крупный план|Отдать фотографию|Поймать его для Матроскина', 2),
('Я купил гирлянду за 700 ₽, продал за 900 ₽, выкупил обратно за 1000 ₽ и снова продал за 1200 ₽. Сколько я на этом заработал?', '400 ₽|300 ₽|500 ₽|200 ₽', 0),
('🏦🤡🪙🛥️🦇','Джокер|Бэтмен возвращается|Тёмный рыцарь|Бэтмен навсегда',2),
('В «Кавказской пленнице» Шурик сам помог похитить Нину. В чём его убедили перед похищением?', 'Нину надо спасти от свадьбы|Нина согласна, это местный обычай|Это съёмки фильма|Это розыгрыш для жениха', 1),
('Оля смотрит на Сашу, Саша смотрит на Диму. Оля замужем, Дима холост. Смотрит ли кто-то в браке на кого-то вне брака?', 'Только если Саша в браке|Нет|Не хватает данных|Да, в любом случае', 3),
('🌰🐿️🧊🦣👶','Ледниковый период|Мадагаскар|Братец медвежонок|Семейка Крудс',0),
('В сказке о Золушке в полночь карета снова стала тыквой. А что стало с туфелькой, которую Золушка потеряла на лестнице?', 'Стала деревянной|Осталась хрустальной|Исчезла|Превратилась в мышь', 1),
('Мужчина смотрит на фото мальчика. «Братьев и сестёр у меня нет, но отец этого мальчика — сын моего отца». Кто на фото?', 'Он сам в детстве|Его отец|Его сын|Его племянник', 2),
('🕶️👽🪳💡🧠','Пятый элемент|Секретные материалы|Охотники за привидениями|Люди в чёрном',3),
('Кирилл финишировал раньше Олега, но позже Иры. Лена обогнала Олега и финишировала сразу за Ирой. В каком порядке пришла эта четвёрка?', 'Ира, Лена, Кирилл, Олег|Ира, Кирилл, Лена, Олег|Лена, Ира, Кирилл, Олег|Ира, Лена, Олег, Кирилл', 0),
('В мультфильме «Винни-Пух идёт в гости» Кролик предложил мёд или сгущёнку. От чего Пух всё-таки согласился отказаться?', 'От мёда|От сгущёнки|От хлеба|От всего сразу', 2),
('🚛📺🚗🏁👮','Такси|Форсаж|Угнать за 60 секунд|Перевозчик',1),
('Ведущий обещал «Если я надену шапку, то станцую». Под утро все спорят, сдержал ли он слово. В каком случае он точно нарушил обещание?', 'Надел шапку и не станцевал|Станцевал без шапки|Не надел и не станцевал|Станцевал в шапке', 0),
('В «Один дома» при пересчёте детей перед отъездом Кевина уже не было среди ребят. Кого по ошибке засчитали вместо него?', 'Двоюродного брата дважды|Водителя микроавтобуса|Одного из грабителей|Соседского мальчишку', 3),
('Маша шепнула Вите «Вчера я сказала, что приду послезавтра». Сегодня пятница. Когда, по вчерашним словам Маши, её ждать?', 'В пятницу|В субботу|В воскресенье|В понедельник', 1),
('📖🐀👨‍🍳🎩🍆','Облачно, возможны осадки в виде фрикаделек|Приключения Десперо|Рататуй|Тайная жизнь домашних животных',2),
('Последний кусок торта съел один из троих. Аня говорит «Это Боря». Боря говорит «Это не я». Витя говорит «Это не Аня». Правду сказал только один. Кто съел торт?', 'Боря|Витя|Не определить|Аня', 3),
('Бутылка лимонада с пробкой стоит 110 ₽. Сама бутылка с лимонадом на 100 ₽ дороже пробки. Сколько стоит пробка?', '5 ₽|10 ₽|1 ₽|15 ₽', 0),]
EMOJI_ROUNDS={1,5,8,11,14,17,21}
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
PHOTOS="""Семейное фото через секунду после фразы «А теперь скажу, что я о вас думаю». Один блаженно улыбается в камеру. Остальные одновременно пытаются остановить его одними взглядами и жестами.
Суровый русский балет. Автосервис получил заказ на «Лебединое озеро». Сидя за столом, изобразите крылья руками. У всех лица умирающих лебедей, а у главного механика — человека, который сейчас выставит счёт.
Кто из вас папа? Один гость с нежностью смотрит на блюдо. Другие заглядывают в него и пальцами показывают, чьи у него глаза и нос. Добейтесь семейного сходства.
Тост пошёл на второй час. Первый оратор бодр и показывает, что остался один пункт. Остальные изображают разные стадии старения. Крайний в кадре уже общается с предками.
Любовный треугольник. Двое нежно держатся за руки, но один из них смотрит на чужую тарелку с такой страстью, что партнёр уже всё понял. Остальные стали свидетелями измены.
Одна голова на всех. Спрячьтесь за плечами одного участника так, чтобы у него на фото оказалось как можно больше рук. Одной он приветствует гостей, другой требует добавки, а лицом показывает, что объелся.
Кухонная мафия. За столом решают судьбу последнего кусочка. Дон выносит приговор большим пальцем, один умоляет о пощаде, остальные делают вид, что вообще за соседним столиком.
Сбой панорамной съёмки. Все повторяют позу и улыбку первого участника. Каждый следующий искажает их чуть сильнее. Последний должен выглядеть так, будто камера окончательно охренела.""".splitlines()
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
        if q['kind']=='quiz' and q['index'] in EMOJI_ROUNDS:
            v['instruction']='Угадайте фильм или мультфильм по смайликам. Выберите один ответ.'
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
