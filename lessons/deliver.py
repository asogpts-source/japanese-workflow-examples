"""Deliver a reviewed public example once. No retries after a write."""
import subprocess, base64, datetime as dt, http.client, json, os, re, sys
from pathlib import Path

CHANNEL = 'UC2bxqg-hiQGSiDIq6gYEIhA'
AUTHOR = 'shigoto_dogu'
HERE = Path(__file__).resolve().parent

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def request(host, path, token, data=None, headers=None, method=None):
    conn = http.client.HTTPSConnection(host, timeout=60)
    h = {'Authorization':'Bearer '+token,'User-Agent':'WorkflowLessons/1.0'}
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        h['Content-Type'] = 'application/json'
    try:
        conn.request(method or ('POST' if data is not None else 'GET'),path,data,{**h, **(headers or {})})
        r = conn.getresponse()
        require(r.status in (200,201),f'{host} HTTP {r.status}; inspect dashboard before any retry')
        return json.loads(r.read())
    finally:
        conn.close()

def qiita(token, article=None):
    def call(path, data=None):
        return request('qiita.com','/api/v2/'+path,token,data)
    require(call('authenticated_user')['id']==AUTHOR,'Wrong Qiita account')
    if article is None:
        for item in call('authenticated_user/items?per_page=20'):
            if item['private'] or item.get('organization_url_name'):
                continue
            key=item['id']
            require(re.fullmatch('[a-f0-9]{20}', key),'Invalid item')
            stats=call('items/'+key)
            if stats['user']['id']==AUTHOR and not stats['private']:
                print(json.dumps({'item':key,'views':stats.get('page_views_count'),
                                  'likes':stats.get('likes_count'),'stocks':stats.get('stocks_count')}))
        print('Qiita read OK')
        return
    title=article['title'].strip()
    body=article['body'].strip()
    tags=article['tags']
    require(5<=len(title)<=100 and len(body)>=400 and 1<=len(tags)<=5,'Invalid article')
    require(not any(i['title'].strip()==title for i in call('authenticated_user/items?per_page=100')),'Duplicate article')
    result=call('items',{'title':title,'body':body,'tags':[{'name':t} for t in tags],'private':False,'tweet':False})
    require(result['user']['id']==AUTHOR and not result['private'],'Check published item')
    print('Published',result['url'])

def edit_qiita(token,article,order):
    key=order['item']
    require(re.fullmatch('[0-9a-f]{20}',key),'Bad item id')
    base='/api/v2/'
    path=base+'items/'+key
    require(request('qiita.com',base+'authenticated_user',token)['id']==AUTHOR,'Wrong Qiita account')
    prior=request('qiita.com',path,token)
    def valid(item):
        return (item['id']==key and item['user']['id']==AUTHOR and not item['private']
                and not item.get('organization_url_name') and item['title']==article['title'])
    require(valid(prior),'Target mismatch')
    norm=lambda s:s.replace('\r\n','\n').strip()
    require(norm(prior['body'])==norm(article['body']),'Body changed; review before editing')
    addition=order['append'].strip()
    require(20<=len(addition)<=1200 and addition not in prior['body'],'Invalid addition')
    body=prior['body'].rstrip()+'\n\n'+addition
    result=request('qiita.com',path,token,{'title':prior['title'],'body':body,
        'tags':[{'name':t['name'],'versions':t.get('versions',[])} for t in prior['tags']]},method='PATCH')
    require(valid(result) and norm(result['body'])==norm(body),'Review update')
    print('Updated https://qiita.com/'+AUTHOR+'/items/'+key)
    read=request('qiita.com',path,token)
    require(valid(read) and norm(read['body'])==norm(body),'Check readback before further changes')
    print('Readback OK',read.get('page_views_count'))

def youtube(token, article=None):
    def gql(query, variables=None):
        reply=request('api.buffer.com','/',token,{'query':query,'variables':variables or {}})
        require(not reply.get('errors'),'Buffer query failed; check scopes and schema')
        return reply['data']
    orgs=gql('{ account { organizations { id } } }')['account']['organizations']
    options=[]
    for org in orgs:
        rows=gql('query($o: OrganizationId!){ channels(input:{organizationId:$o}){id service serviceId} }',{'o':org['id']})['channels']
        options.extend((org['id'],x['id']) for x in rows if x['service']=='youtube' and x['serviceId']==CHANNEL)
    require(len(options)==1,'Connect exactly one matching YouTube channel in Buffer Free')
    print('YouTube channel matched')
    if article is None:
        return
    org,channel=options[0]
    raw=Path('lesson.mp4').read_bytes()
    require(10000<len(raw)<100*1024**2 and raw[4:8]==b'ftyp','Invalid movie')
    enc=lambda s:base64.b64encode(s.encode()).decode()
    asset=request('uploads.buffer.com','/uploads',token,raw,{'Tus-Resumable':'1.0.0',
        'Upload-Length':str(len(raw)),'Content-Type':'application/offset+octet-stream',
        'Upload-Metadata':'filename '+enc('lesson.mp4')+',organizationId '+enc(org)})
    require(asset.get('status')=='ready' and asset.get('type')=='video','Video not ready')
    data={'channelId':channel,'text':article['description'],'mode':'shareNow','schedulingType':'automatic',
          'aiAssisted':True,'needsApproval':False,'assets':[{'video':{'id':asset['id']}}],
          'metadata':{'youtube':{'title':article['title'],'categoryId':'27','type':'short',
              'privacy':'public','isAiGenerated':True,'madeForKids':False}}}
    result=gql('mutation($input: CreatePostInput!){createPost(input:$input){__typename ... on PostActionSuccess{post{id status}} ... on InvalidInputError{message} ... on UnauthorizedError{message} ... on RestProxyError{message} ... on LimitReachedError{message} ... on UnexpectedError{message} ... on NotFoundError{message}}}',{'input':data})['createPost']
    if result.get('__typename')!='PostActionSuccess':
        msg=str(result.get('message','')).replace(token,'[redacted]')
        msg=re.sub(r'https?://\S+|[\w./+=-]{18,}|\S+@\S+','[redacted]',msg)
        print('Provider rejection',result.get('__typename'),re.sub(r'[^a-zA-Z0-9 ,.?_-]',' ',msg)[:220])
        raise SystemExit('Check Buffer; do not automatically resend')
    print('Buffer accepted; verify Sent and Studio',result['post']['id'],result['post']['status'])

def main():
    mode=sys.argv[1]
    key='ASO_VENTURES_QIITA_API_KEY' if mode in ('qiita','qiita-edit') else 'BUFFER_API_KEY'
    token=os.getenv(key)
    if mode in ('check','check-qiita','check-buffer'):
        missing=[]
        for name,fn in [('ASO_VENTURES_QIITA_API_KEY',qiita),('BUFFER_API_KEY',youtube)]:
            if mode!='check' and mode!=('check-qiita' if fn is qiita else 'check-buffer'):
                continue
            if not os.getenv(name):
                print(name,'not configured')
                missing.append(name)
                continue
            try:
                fn(os.environ[name])
            except (SystemExit,Exception) as e:
                print(name,'connection failed',str(e) if isinstance(e,SystemExit) else type(e).__name__)
                missing.append(name)
        if missing:
            print('::warning::Some connections are pending. No posts sent.')
        return
    require(mode in ('youtube','qiita','qiita-edit') and token,'No publishing key')
    require(os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Reruns cannot publish')
    order=json.loads((HERE/'request.json').read_text())
    require(order['mode']==mode and order['confirm']=='publish-public-example','Not approved')
    created=dt.datetime.fromisoformat(order['issuedAt'].replace('Z','+00:00'))
    age=(dt.datetime.now(dt.timezone.utc)-created).total_seconds()
    require(-120<=age<1800,'Expired; review before proceeding')
    path=HERE/('current.json' if mode=='youtube' else 'article.json')
    raw=path.read_bytes()
    blob=subprocess.check_output(['git','rev-parse','HEAD:lessons/'+path.name],text=True).strip()
    require(blob==order['blob'],'Reviewed content changed')
    for commit in subprocess.check_output(['git','log','--format=%H','--','lessons/request.json'],text=True).splitlines()[1:]:
        previous=subprocess.run(['git','show',commit+':lessons/request.json'],capture_output=True)
        if previous.returncode==0:
            past=json.loads(previous.stdout)
            require(past.get('mode')!=mode or (past.get('id')!=order['id'] and past.get('blob')!=blob),'Duplicate request')
    article=json.loads(raw)
    require(article['id']==order['id'] and re.fullmatch('[a-z0-9-]{5,70}',article['id']),'Invalid lesson id')
    if mode=='qiita-edit':
        edit_qiita(token,article,order)
    else:
        (youtube if mode=='youtube' else qiita)(token,article)

if __name__=='__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit('Delivery failed: '+type(error).__name__+'; verify before retrying') from None
