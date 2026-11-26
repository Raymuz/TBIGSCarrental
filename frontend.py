import os, requests
from tbigs_gradio import build_app, CSS, THEME

def make_adapters(url,token):
    headers={'Authorization':'Bearer '+token}
    def ask(message,history):
        r=requests.post(url+'/api/v1/chat',headers=headers,json={'message':message,'history':history[-20:]},timeout=300); r.raise_for_status(); reply=r.json()['reply']
        history.extend([{'role':'user','content':message},{'role':'assistant','content':reply}]); history[:]=history[-20:]; return reply
    def fleet():
        r=requests.get(url+'/api/v1/fleet',headers=headers,timeout=30); return r.json()
    return ask,fleet

def launch(url,token,*,share=False,auth=None,port=7860,host='127.0.0.1',prevent_thread_lock=False):
    if not auth: raise ValueError('Preview requires authentication')
    ask,fleet=make_adapters(url,token)
    return build_app(ask,fleet,admin=False).queue(default_concurrency_limit=2,max_size=30).launch(server_name=host,server_port=port,share=share,auth=auth,theme=THEME,css=CSS,show_error=False,prevent_thread_lock=prevent_thread_lock)

if __name__=='__main__':
    password=os.environ['TBIGS_PREVIEW_PASSWORD']
    if len(password)<12: raise ValueError('Use a password of at least 12 characters')
    launch(os.environ.get('TBIGS_API_URL','http://backend:8000'),os.environ['TBIGS_API_TOKEN'],auth=('tbigs',password),host='0.0.0.0')
