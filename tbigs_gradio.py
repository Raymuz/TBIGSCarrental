"""TBIGS Rental AI — Gradio 6 interface. Run standalone or import in Colab."""
import os, html
import gradio as gr
SITE='https://tbigs-rental.ntmcm.com/'
CSS='''
.gradio-container {max-width:1440px!important;margin:auto!important;font-family:Inter,system-ui,sans-serif!important;}
#brand {background:#10283f;color:#fff;padding:24px 30px;border-radius:18px;display:flex;align-items:center;justify-content:space-between;gap:20px;flex-wrap:wrap}
#brand h1{font-size:27px;margin:0;color:white;letter-spacing:-.7px} #brand p{margin:6px 0;color:#c9d8e5} #brand a{color:white;border:1px solid #7890a5;padding:10px 16px;border-radius:9px;text-decoration:none}
#hero {background:linear-gradient(115deg,#15344f,#254d62);color:white;border-radius:18px;padding:30px;margin:10px 0} #hero h2{font-size:32px;color:white;margin:8px 0} #hero p{color:#dce7ef;margin:6px 0} .eyebrow{font-size:11px;letter-spacing:2px;font-weight:700;color:#a9d8c7} .tile{border:1px solid #cbd5e1;border-radius:12px;padding:16px;margin:4px 0} .tile h3{margin:0 0 6px;font-size:16px} .tile p{margin:0;font-size:13px;opacity:.8} .note{font-size:12px;opacity:.8;padding:8px 0} #assistant{border-radius:14px} footer{display:none!important}
'''
THEME=gr.themes.Soft(primary_hue='teal',secondary_hue='slate',neutral_hue='slate',radius_size='lg')

def build_app(ask=None, fleet=None, *, admin=False):
    """ask(message, history) uses existing notebook controller; fleet() uses approved projection.
    admin=True exposes operator diagnostics; launch only with authentication or privately.
    """
    def respond(message, transcript, context):
        message=(message or '').strip()[:3000]
        if not message: return '',transcript,context
        transcript=list(transcript or []); context=list(context or [])
        if ask is None:
            reply='This is a design preview. The GPT service is not connected. Visit the [official TBIGS website]('+SITE+') for current rental information.'
        else:
            try: reply=ask(message,context) or 'No answer returned. Please try again.'
            except Exception: reply='The assistant is temporarily unavailable. Please try again or use the official website.'; context=[]
        transcript.extend([{'role':'user','content':message},{'role':'assistant','content':reply}])
        return '',transcript,context
    def load_fleet():
        if fleet is None: return [],'Fleet connection not configured. No live availability is displayed.'
        try:
            data=fleet()
            if data.get('error'): return [],'Fleet mapping is not available. Contact TBIGS for current inventory.'
            keys=['vehicle_name','year','rental_category','daily_rate','weekly_rate','availability_status']
            return [[str(v.get(k,'')) for k in keys] for v in data.get('vehicles',[])], 'Inventory snapshot — date-specific availability is not confirmed.'
        except Exception: return [],'Fleet service temporarily unavailable.'
    def booking(kind,start,end,use):
        if not start or not end: return 'Enter pickup and return dates.',gr.update()
        if end<=start: return 'Return date must be after pickup date.',gr.update()
        return 'Inquiry prepared. No reservation or payment has been made.',f'I need a {kind} rental from {start} to {end} for {use}. Please explain available options and next steps.'
    with gr.Blocks(title='TBIGS Rental AI') as app:
        gr.HTML(f'<div id="brand"><div><div class="eyebrow">TBIGS LLC · WICHITA FALLS, TEXAS</div><h1>TBIGS Rental AI</h1><p>Rental concierge &amp; customer success</p></div><a href="{SITE}" target="_blank" rel="noopener">Official website ↗</a></div>')
        gr.HTML('<div id="hero"><div class="eyebrow">YOUR JOURNEY STARTS HERE</div><h2>Find your next ride.</h2><p>Explore rental options, plan your trip and get help from your AI rental concierge.</p></div>')
        gr.Markdown('**'+('GPT connected' if ask else 'Design preview — GPT not connected')+'** · '+('Fleet connector supplied; mapping verified on request' if fleet else 'Fleet not connected')+' · Booking writes not enabled')
        context=gr.State([])
        with gr.Tabs():
            with gr.Tab('AI Concierge'):
                with gr.Row():
                    with gr.Column(scale=1,min_width=220):
                        gr.Markdown('### How can we help?')
                        quick=[]
                        for label,prompt in [('Find a vehicle','What vehicles are available?'),('GIG driver rentals','Explain the GIG rental options and policies.'),('Rental costs','Help me understand rental pricing.'),('Manage rental','How can I manage my existing reservation?'),('Roadside help','What should I do if my rental breaks down?')]:
                            quick.append((gr.Button(label),prompt))
                        gr.HTML('<div class="tile"><h3>Safe &amp; secure</h3><p>Never send card numbers, driver license images or passwords in chat.</p></div>')
                    with gr.Column(scale=3):
                        chat=gr.Chatbot(label='TBIGS concierge',height=470,elem_id='assistant',value=[])
                        message=gr.Textbox(placeholder='Ask about rentals, policies or support…',show_label=False,lines=2,max_lines=4)
                        with gr.Row():
                            send=gr.Button('Send message',variant='primary'); clear=gr.Button('New conversation')
                        for b,p in quick: b.click(lambda p=p:p,outputs=message,api_visibility='private')
                        for event in [send.click,message.submit]: event(respond,[message,chat,context],[message,chat,context],api_visibility='private')
                        clear.click(lambda:('',[],[]),outputs=[message,chat,context],api_visibility='private')
            with gr.Tab('Fleet & Rates'):
                gr.Markdown('### Explore our fleet\nRates and vehicle details are shown only from approved business records.')
                refresh=gr.Button('Refresh fleet',variant='primary')
                table=gr.Dataframe(headers=['Vehicle','Year','Category','Daily rate','Weekly rate','Status'],interactive=False,datatype=['str']*6)
                fleet_note=gr.Markdown('Select Refresh fleet to retrieve the approved inventory snapshot.')
                refresh.click(load_fleet,outputs=[table,fleet_note],api_visibility='private')
            with gr.Tab('Plan a Rental'):
                gr.Markdown('### Rental inquiry\nPrepare your requirements and continue with the AI concierge. This does not reserve a vehicle.')
                kind=gr.Radio(['Daily','Weekly','GIG','Long-term'],value='Daily',label='Rental type')
                with gr.Row():
                    start=gr.DateTime(label='Pickup date',include_time=False,type='string'); end=gr.DateTime(label='Return date',include_time=False,type='string')
                use=gr.Dropdown(['Personal','GIG / delivery','Business','Other'],value='Personal',label='Intended use')
                prepare=gr.Button('Prepare rental inquiry',variant='primary'); status=gr.Markdown(); draft=gr.Textbox(label='Copy this inquiry to AI Concierge',interactive=False)
                prepare.click(booking,[kind,start,end,use],[status,draft],api_visibility='private')
            with gr.Tab('Customer Support'):
                gr.Markdown('### Here to help\nFor immediate danger or a medical emergency, call 911. For rental support, use the official TBIGS website or ask the concierge about the approved procedure.')
                gr.HTML(f'<div class="tile"><h3>Reservations, extensions &amp; returns</h3><p><a href="{SITE}" target="_blank" rel="noopener">Visit official TBIGS website</a></p></div>')
            with gr.Tab('Business Consulting'):
                gr.Markdown('### Grow your rental business\nAsk the AI concierge about fleet acquisition, operating costs, marketing, profitability or business planning. Estimates must be distinguished from verified company data.')
            if admin:
                with gr.Tab('Operator Diagnostics'):
                    gr.Markdown('### Integration status\nPrivate operator preview. No credentials, customer records or write actions are exposed.')
                    gr.JSON(value={'gpt_controller_supplied':ask is not None,'fleet_connector_supplied':fleet is not None,'transaction_writes':False,'production_deployed':False},label='Runtime configuration')
        gr.HTML('<div class="note">TBIGS LLC · AI assistance may be incomplete. Official rental terms and confirmed reservations control.</div>')
    return app

def launch_app(ask=None,fleet=None,*,share=False,auth=None,admin=False):
    if share and not auth: raise ValueError('Shared preview requires authentication.')
    if admin and not auth: raise ValueError('Operator workspace requires authentication.')
    return build_app(ask,fleet,admin=admin).queue(default_concurrency_limit=1).launch(share=share,auth=auth,theme=THEME,css=CSS,show_error=False)

if __name__=='__main__':
    launch_app()
