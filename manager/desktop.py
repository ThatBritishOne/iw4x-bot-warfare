"""Native Tk desktop for registered local workspaces and SSH-forwarded agents."""
import json
from pathlib import Path
import queue
import threading
import time
import webbrowser
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from .client import LocalClient, RemoteClient, AnalyticsSession


class Desktop:
    def __init__(self,root,data):
        self.root=root
        self.root.title('Bot Warfare Manager')
        self.root.geometry('1080x730')
        self.root.minsize(820,610)
        self.client=None
        self.analytics=None
        self.busy=False
        self.results=queue.Queue()
        self.controls=[]
        self.mode=tk.StringVar(value='Local')
        self.data=tk.StringVar(value=str(data))
        self.port=tk.StringVar(value='8767')
        self.token=tk.StringVar()
        self.notice=tk.StringVar(value='Open a workspace or connect to an agent.')
        self.target=tk.StringVar(value='Not connected')
        self.runtime=tk.StringVar(value='—')
        self.policy=tk.StringVar(value='—')
        self.samples=tk.StringVar(value='—')
        self.maintenance=tk.StringVar(value='—')
        self.build()
        root.protocol('WM_DELETE_WINDOW',self.close)
        root.after(100,self.poll)
        if (Path(data)/'manager.json').is_file():
            root.after(250,self.connect)

    def button(self,parent,label,callback,**kwargs):
        b=ttk.Button(parent,text=label,command=callback)
        b.pack(side=kwargs.pop('side','left'),padx=4,pady=4,**kwargs)
        self.controls.append(b)
        return b

    def build(self):
        style=ttk.Style(self.root)
        style.theme_use('clam')
        bg='#171b21'; panel='#212730'; fg='#e4e9f0'
        self.root.configure(bg=bg)
        style.configure('.',background=bg,foreground=fg,font=('Segoe UI',10))
        style.configure('TFrame',background=bg)
        style.configure('TLabelframe',background=bg,foreground=fg)
        style.configure('TLabelframe.Label',background=bg,foreground=fg)
        style.configure('TButton',background=panel,foreground=fg,padding=6)
        style.map('TButton',background=[('active','#34465c')])
        style.configure('TEntry',fieldbackground=panel,foreground=fg,insertcolor=fg)
        style.configure('TNotebook',background=bg,borderwidth=0)
        style.configure('TNotebook.Tab',background=panel,foreground=fg,padding=(14,8))
        style.map('TNotebook.Tab',background=[('selected','#334358')])
        style.configure('Treeview',background=panel,fieldbackground=panel,foreground=fg,rowheight=28)
        style.configure('Treeview.Heading',background='#303946',foreground=fg)
        style.map('Treeview',background=[('selected','#365b88')])
        top=ttk.Frame(self.root,padding=(20,15))
        top.pack(fill='x')
        ttk.Label(top,text='Bot Warfare Manager',font=('Segoe UI',20,'bold')).pack(side='left')
        ttk.Label(top,textvariable=self.target).pack(side='right')
        tabs=ttk.Notebook(self.root)
        tabs.pack(fill='both',expand=True,padx=20,pady=(0,10))
        self.connection=ttk.Frame(tabs,padding=16)
        self.overview=ttk.Frame(tabs,padding=16)
        self.manage=ttk.Frame(tabs,padding=16)
        self.learning=ttk.Frame(tabs,padding=16)
        self.activity=ttk.Frame(tabs,padding=16)
        for page,title in [(self.connection,'Connection'),(self.overview,'Overview'),(self.manage,'Runtime'),(self.learning,'Learning'),(self.activity,'Activity')]:
            tabs.add(page,text=title)
        self.tabs=tabs
        self.connection_page()
        row=ttk.Frame(self.overview);row.pack(fill='x')
        for title,var in [('Runtime files',self.runtime),('Observed policy',self.policy),('Accepted samples',self.samples),('Remote maintenance',self.maintenance)]:
            card=ttk.LabelFrame(row,text=title,padding=10);card.pack(side='left',fill='both',expand=True,padx=4)
            ttk.Label(card,textvariable=var,wraplength=190,font=('Segoe UI',12,'bold')).pack()
        tools=ttk.Frame(self.overview);tools.pack(fill='x',pady=6)
        self.button(tools,'Refresh',self.refresh)
        self.button(tools,'Download human archives',self.download)
        self.button(tools,'Open map analytics',self.open_analytics)
        self.button(tools,'Stop analytics',self.stop_analytics)
        self.cohorts=self.table(self.overview,('Cohort','Live archives','Historical','MiB'),height=12)
        row=ttk.LabelFrame(self.manage,text='Game files',padding=10);row.pack(fill='x',pady=6)
        self.button(row,'Install runtime ZIP',lambda:self.game_action('install'))
        self.button(row,'Deploy model ZIP',lambda:self.game_action('deploy'))
        self.button(row,'Apply preset',lambda:self.game_action('configure'))
        self.button(row,'Rollback selected transaction',lambda:self.game_action('rollback'))
        ttk.Label(self.manage,text='Stop the game before making changes. Remote changes also require a one-use authorisation on the host.',wraplength=900).pack(anchor='w',pady=8)
        self.transactions=self.table(self.manage,('Transaction','Action','State'),height=12)
        row=ttk.LabelFrame(self.learning,text='Local workspace only',padding=10);row.pack(fill='x',pady=6)
        for title,fn in [('Import historical archives',self.import_archives),('Collect once',self.collect),('Train candidate',self.train),('Package selected candidate',self.release)]:
            self.button(row,title,fn)
        ttk.Label(self.learning,text='Training uses the existing candidate pipeline. A passing model is not deployed automatically.',wraplength=900).pack(anchor='w',pady=8)
        self.jobs=self.table(self.learning,('Model','State','Stage','Candidate loss','Eligible'),height=12)
        self.log=tk.Text(self.activity,bg='#11151a',fg='#e4e9f0',insertbackground='white',state='disabled',wrap='word',height=20)
        self.log.pack(fill='both',expand=True)
        ttk.Label(self.root,textvariable=self.notice,wraplength=950,padding=(20,8)).pack(fill='x')

    def table(self,parent,columns,height):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True,pady=8)
        tree=ttk.Treeview(frame,columns=columns,show='headings',height=height,selectmode='browse')
        bar=ttk.Scrollbar(frame,orient='vertical',command=tree.yview);tree.configure(yscrollcommand=bar.set)
        bar.pack(side='right',fill='y');tree.pack(fill='both',expand=True)
        for i,c in enumerate(columns):
            tree.heading(c,text=c)
            tree.column(c,width=300 if i==0 else 130,minwidth=85)
        return tree

    def connection_page(self):
        local=ttk.LabelFrame(self.connection,text='Local game or training workspace',padding=12);local.pack(fill='x',pady=6)
        ttk.Entry(local,textvariable=self.data,width=60).pack(side='left',fill='x',expand=True,padx=4)
        self.button(local,'Browse',lambda:self.choose_dir(self.data))
        self.button(local,'Open',lambda:self.select_mode('Local'))
        row=ttk.Frame(self.connection);row.pack(fill='x')
        self.button(row,'Register game',lambda:self.setup(False))
        self.button(row,'Create offline workspace',lambda:self.setup(True))
        remote=ttk.LabelFrame(self.connection,text='Remote agent via SSH forwarding',padding=12);remote.pack(fill='x',pady=16)
        ttk.Label(remote,text='Local forwarded port').grid(row=0,column=0,sticky='w',pady=6)
        ttk.Entry(remote,textvariable=self.port,width=12).grid(row=0,column=1,sticky='w',padx=8)
        ttk.Label(remote,text='Agent token').grid(row=1,column=0,sticky='w',pady=6)
        ttk.Entry(remote,textvariable=self.token,show='*',width=50).grid(row=1,column=1,sticky='w',padx=8)
        buttons=ttk.Frame(remote);buttons.grid(row=2,column=0,columnspan=2,sticky='w')
        self.button(buttons,'Connect to agent',lambda:self.select_mode('Remote'))
        self.button(buttons,'Disconnect',self.disconnect)
        ttk.Label(self.connection,text='The agent listens only on the remote host’s loopback address. Establish an SSH tunnel first; tokens stay in memory.',wraplength=850).pack(anchor='w')

    def choose_dir(self,var):
        path=filedialog.askdirectory(parent=self.root)
        if path:
            var.set(path)

    def select_mode(self,mode):
        self.mode.set(mode);self.connect()

    def connect(self):
        try:
            client=LocalClient(self.data.get()) if self.mode.get()=='Local' else RemoteClient(self.port.get(),self.token.get())
            label=str(client.data) if isinstance(client,LocalClient) else f'Agent through 127.0.0.1:{client.port}'
        except Exception as exc:
            messagebox.showerror('Connection',str(exc));return
        def done(result):
            self.client=client
            self.target.set(label)
            self.token.set('')
            self.show(result)
            self.tabs.select(self.overview)
        self.work('Connecting',client.overview,done)

    def disconnect(self):
        self.client=None;self.token.set('');self.target.set('Not connected')
        for var in (self.runtime,self.policy,self.samples,self.maintenance):
            var.set('—')
        for tree in (self.cohorts,self.transactions,self.jobs):
            self.fill(tree,[])
        self.notice.set('Disconnected')

    def setup(self,offline):
        try:
            client=LocalClient(self.data.get())
        except ValueError as exc:
            messagebox.showerror('Workspace',str(exc),parent=self.root);return
        args=['setup','--offline-workspace']
        if not offline:
            game=filedialog.askdirectory(title='Select IW4x game root containing userraw',parent=self.root)
            if not game:return
            args=['setup','--game',game]
        def done(_):
            self.mode.set('Local')
            self.root.after(100,self.connect)
        self.work('Creating workspace',lambda:client.run(*args),done)

    def work(self,title,fn,done=None):
        if self.busy:return
        self.busy=True
        self.notice.set(title+'…')
        for b in self.controls:b.state(['disabled'])
        def worker():
            try:self.results.put((title,fn(),None,done))
            except Exception as exc:self.results.put((title,None,str(exc),done))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        try:
            title,result,error,done=self.results.get_nowait()
        except queue.Empty:
            self.root.after(100,self.poll);return
        self.busy=False
        for b in self.controls:b.state(['!disabled'])
        self.notice.set(title+(' failed' if error else ' complete'))
        self.log.configure(state='normal')
        self.log.insert('end',title+'\n'+(error or json.dumps(result,indent=2,default=str))+'\n\n')
        if int(self.log.index('end-1c').split('.')[0])>3000:self.log.delete('1.0','1000.0')
        self.log.see('end');self.log.configure(state='disabled')
        if error:messagebox.showerror(title,error,parent=self.root)
        elif done:done(result)
        self.root.after(100,self.poll)

    def refresh(self):
        if self.client:self.work('Refreshing',self.client.overview,self.show)
        else:messagebox.showinfo('Connection','Connect a workspace first.')

    def fill(self,tree,rows):
        tree.delete(*tree.get_children())
        for row in rows:tree.insert('','end',values=row)

    def show(self,result):
        s=result['status'];h=result['history']
        self.runtime.set('Present' if s['runtime_present'] else 'Not detected')
        observed=s.get('observed_policy')
        self.policy.set(str(observed.get('id','Unknown') if isinstance(observed,dict) else observed or 'Unknown'))
        self.samples.set(f"{s.get('totals',{}).get('accepted',0):,}")
        grant=result.get('maintenance')
        self.maintenance.set(grant['action']+' authorised' if grant else 'Not armed' if isinstance(self.client,RemoteClient) else 'Local')
        names=set(s['cohorts'])|set(h['legacy'])
        self.fill(self.cohorts,[(n,s['cohorts'].get(n,{}).get('archives',0),h['legacy'].get(n,0),round(s['cohorts'].get(n,{}).get('bytes',0)/1048576,2)) for n in sorted(names)])
        self.fill(self.transactions,[(r['id'],r['action'],r['status']) for r in h['transactions']])
        self.fill(self.jobs,[(r['name'],r['state'],r['stage'],r['comparison'].get('candidate_loss'),r['comparison'].get('recommended_for_live_trial')) for r in h['jobs']])

    def local(self):
        if not isinstance(self.client,LocalClient):
            messagebox.showinfo('Local workspace required','Select a local workspace first.')
            return None
        return self.client

    def run_local(self,title,*args):
        client=self.local()
        if client:self.work(title,lambda:client.run(*args),lambda _:self.root.after(100,self.refresh))

    def selected(self,tree):
        selection=tree.selection()
        return tree.item(selection[0],'values')[0] if selection else None

    def game_action(self,action):
        client=self.client
        if not client:
            messagebox.showinfo('Connection','Connect a workspace first.');return
        params={}
        if action in ('install','deploy'):
            path=filedialog.askopenfilename(title='Choose trusted package',filetypes=[('ZIP package','*.zip')],parent=self.root)
            if not path:return
            params['package']=path
            if action=='deploy':
                value=simpledialog.askinteger('Influence','Policy influence (0–50)',initialvalue=10,minvalue=0,maxvalue=50,parent=self.root)
                if value is None:return
                params['influence']=value
        elif action=='configure':
            value=simpledialog.askstring('Preset','Enter compatibility, human-like or performance',initialvalue='human-like',parent=self.root)
            if value is None:return
            if value not in ('compatibility','human-like','performance'):
                messagebox.showerror('Preset','Unknown preset');return
            params['preset']=value
            params['telemetry']=messagebox.askyesno('Telemetry','Enable telemetry? Confirm players have been informed.',parent=self.root)
        else:
            tx=self.selected(self.transactions)
            if not tx:
                messagebox.showinfo('Rollback','Select a transaction first.');return
            params['transaction']=tx
        msg=f'{action.title()} on {self.target.get()}?\n\nConfirm that the game is stopped and the selected package or settings are trusted.'
        if isinstance(client,RemoteClient):msg+='\nThe host must also be armed for this operation.'
        if messagebox.askyesno('Confirm maintenance',msg,parent=self.root):
            self.work(action.title(),lambda:client.action(action,confirmed=True,**params),lambda _:self.root.after(100,self.refresh))

    def open_analytics(self):
        client=self.local()
        if not client:return
        if self.analytics is not None:
            messagebox.showinfo('Analytics','Stop the existing analytics session before starting a new one.');return
        maps=filedialog.askdirectory(title='Optional minimap directory (cancel to skip)',parent=self.root)
        selected=simpledialog.askstring('Compare cohorts','Optional: up to four learned cohort names separated by commas. Leave blank for automatic selection.',parent=self.root)
        if selected is None:return
        names=[s.strip() for s in selected.split(',') if s.strip()] or None
        port=simpledialog.askinteger('Analytics port','Local port',initialvalue=8765,minvalue=1024,maxvalue=65535,parent=self.root)
        if port is None:return
        def start():
            session=AnalyticsSession(client.data,maps or None,port,names)
            self.analytics=session
            return {'url':session.url,'data':'Frozen snapshot; restart to refresh'}
        self.work('Starting analytics',start,lambda result:webbrowser.open(result['url']))

    def stop_analytics(self):
        if self.analytics:
            session=self.analytics
            def stop():
                session.close()
                self.analytics=None
                return 'Analytics stopped'
            self.work('Stopping analytics',stop)

    def download(self):
        client=self.client
        if not isinstance(client,RemoteClient):
            messagebox.showinfo('Remote connection required','Connect the remote agent first.');return
        parent=filedialog.askdirectory(title='Save private human archives in this folder',parent=self.root)
        if not parent:return
        destination=Path(parent)/('human-snapshot-'+str(time.time_ns()))
        if messagebox.askyesno('Download human archives','Copy human telemetry to this private local folder?'):
            self.work('Downloading human archives',lambda:client.download_human(destination),
                      lambda result:messagebox.showinfo('Snapshot ready',result['destination']))

    def import_archives(self):
        if not self.local():return
        source=filedialog.askdirectory(title='Frozen historical archives',parent=self.root)
        if not source:return
        name=simpledialog.askstring('Cohort','Cohort (human, baseline, context or learned-LABEL)',initialvalue='human',parent=self.root)
        if name and messagebox.askyesno('Import','Confirm these are frozen historical archives with correct provenance.'):
            self.run_local('Importing archives','import-legacy',source,name,'--frozen')

    def collect(self):
        if messagebox.askyesno('Collect','Confirm no other collector reads this same live console.'):
            self.run_local('Collecting','collect')

    def train(self):
        if not self.local():return
        name=simpledialog.askstring('New candidate','Version name',parent=self.root)
        if not name:return
        ref=filedialog.askopenfilename(title='Trusted reference checkpoint',parent=self.root)
        if not ref:return
        dataset=filedialog.askdirectory(title='Exact reference training dataset',parent=self.root)
        if dataset and messagebox.askyesno('Train','Confirm this is an offline training computer. Training can take a long time.'):
            self.run_local('Training candidate','train',name,'--reference',ref,'--reference-data',dataset,'--offline','--device','auto')

    def release(self):
        if not self.local():return
        name=self.selected(self.jobs)
        if name:self.run_local('Packaging candidate','release',name)
        else:messagebox.showinfo('Release','Select a completed candidate first.')

    def close(self):
        if self.busy:
            messagebox.showinfo('Operation running','Wait for the current operation to finish before closing.');return
        if self.analytics is not None:self.analytics.close()
        self.root.destroy()


def launch(data):
    try:
        root=tk.Tk()
    except tk.TclError as exc:
        raise ValueError('Desktop requires a graphical session and Tk support') from exc
    Desktop(root,data)
    root.mainloop()
