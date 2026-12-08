# -*- coding: utf-8 -*-
import ctypes
import datetime
import json
from collections import Counter
import os
import sys
import subprocess
import tempfile
import shutil
import wave
import hashlib
import urllib.request
import zipfile
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

ROOT = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(ROOT, 'Bell_Settings')
TIMES_FILE = os.path.join(SETTINGS, 'Daily_Bell_Times.txt')
DAYS_FILE = os.path.join(SETTINGS, 'Weekly_Days_To_Dissable_Bell.txt')
APP_FILE = os.path.join(SETTINGS, 'App_Settings.json')
AUDIO_DIR = os.path.join(ROOT, 'Bells_Audios')
SONG_DIR = os.path.join(ROOT, 'Music_And_Songs')
IMG_DIR = os.path.join(ROOT, 'Program_Files', 'imgs')
FFMPEG_DIR = os.path.join(ROOT, 'Program_Files', 'FFmpeg')
FFMPEG = os.path.join(FFMPEG_DIR, 'ffmpeg.exe')
FFMPEG_VERSION_FILE = os.path.join(FFMPEG_DIR, 'ffmpeg-version.txt')
FFMPEG_VERSION_URL = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip.ver'
FFMPEG_ZIP_URL = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
FFMPEG_SHA256_URL = FFMPEG_ZIP_URL + '.sha256'
ACCENT = '#952929'
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
PROTECTED_SONGS = {'GAUMEE SALAAM (NO MUSIC).wav', 'GAUMEE SALAAM (WITH MUSIC).mp3'}
PROTECTED_BELL_AUDIO = {'BELL.wav','MUH_BELL.wav'}

class RoundedButton(tk.Canvas):
    def __init__(self,parent,text,command,soft=False,width=None,height=38,font_size=9,circle=False):
        self._text=text;self._command=command;self._soft=soft;self._font_size=font_size;self._circle=circle
        self._wraplength=0;self._justify='center';self._anchor='center';self._enabled=True;self._hover=False
        natural=max(92,len(text)*8+28)
        tk.Canvas.__init__(self,parent,width=width or natural,height=height,background='white',highlightthickness=0,borderwidth=0,cursor='hand2')
        self.bind('<Configure>',lambda e:self.redraw());self.bind('<Enter>',self.on_enter);self.bind('<Leave>',self.on_leave);self.bind('<Button-1>',self.on_click);self.redraw()
    def configure(self,cnf=None,**kwargs):
        for key in ('text','command','wraplength','justify','anchor','state'):
            if key in kwargs:
                value=kwargs.pop(key)
                if key=='text':self._text=value
                elif key=='command':self._command=value
                elif key=='wraplength':self._wraplength=value
                elif key=='justify':self._justify=value
                elif key=='anchor':self._anchor=value
                elif key=='state':self._enabled=value!='disabled'
        result=tk.Canvas.configure(self,cnf,**kwargs);self.redraw();return result
    config=configure
    def redraw(self):
        if not hasattr(self,'_text'):return
        self.delete('all');w=max(2,self.winfo_width());h=max(2,self.winfo_height())
        if not self._enabled:fill='#E7E7E9';fg='#9A9BA1'
        elif self._soft:fill='#F5E8E8' if self._hover else '#FBF3F3';fg=ACCENT
        else:fill='#7E2222' if self._hover else ACCENT;fg='white'
        if self._circle:
            side=min(w,h)-2; left=(w-side)/2; top=(h-side)/2
            self.create_oval(left,top,left+side,top+side,fill=fill,outline=fill)
        else:
            self.create_rectangle(0,0,w,h,fill=fill,outline=fill)
        if self._anchor in ('w','nw','sw'):x=14;anchor='w';width=max(20,w-28)
        elif self._anchor in ('e','ne','se'):x=w-14;anchor='e';width=max(20,w-28)
        else:x=w/2;anchor='center';width=max(20,(self._wraplength or w-20))
        if self._wraplength:width=min(width,self._wraplength)
        self.create_text(x,h/2,text=self._text,fill=fg,font=('Segoe UI',self._font_size,'bold'),anchor=anchor,justify=self._justify,width=width)
    def on_enter(self,event=None):self._hover=True;self.redraw()
    def on_leave(self,event=None):self._hover=False;self.redraw()
    def on_click(self,event=None):
        if self._enabled and self._command:self._command()

class MCI:
    def __init__(self):
        self.winmm = ctypes.windll.winmm
        self.winmm.mciSendStringW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
        self.winmm.mciSendStringW.restype = ctypes.c_uint
        self.winmm.mciGetErrorStringW.argtypes = [ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_uint]
        self.winmm.mciGetErrorStringW.restype = ctypes.c_int
        self.opened = set()
    def call(self, command):
        buf = ctypes.create_unicode_buffer(512)
        err = self.winmm.mciSendStringW(command, buf, 512, 0)
        if err:
            msg = ctypes.create_unicode_buffer(512)
            self.winmm.mciGetErrorStringW(err, msg, 512)
            raise RuntimeError(msg.value or 'Windows could not play this media file.')
        return buf.value
    def close(self, alias):
        try: self.call('close ' + alias)
        except Exception: pass
        self.opened.discard(alias)
    def open(self, path, alias):
        self.close(alias)
        ext = os.path.splitext(path)[1].lower()
        kind = 'waveaudio' if ext == '.wav' else 'mpegvideo'
        self.call('open "%s" type %s alias %s' % (path.replace('"',''), kind, alias))
        self.opened.add(alias)
        self.call('set %s time format milliseconds' % alias)
        if ext == '.mp4':
            try: self.call('window %s state hide' % alias)
            except Exception: pass
    def status(self, alias, key):
        try: return int(self.call('status %s %s' % (alias, key)) or '0')
        except Exception: return 0
    def close_all(self):
        for alias in list(self.opened): self.close(alias)

class SchoolBellApp:
    def __init__(self, root):
        self.root = root
        self.mci = MCI()
        self.bells = self.read_bells()
        self.disabled_days = self.read_disabled()
        self.song_files = self.list_files(SONG_DIR)
        self.bell_files = self.list_files(AUDIO_DIR)
        self.song_cache = {}
        self.current_song = None
        self.song_text_buttons=[];self.bell_text_buttons=[]
        self.bell_temp = None
        self._ffmpeg_checked = False
        self.last_minute = None
        self.song_loaded = False
        self.song_length = 0
        self.song_paused = False
        self.song_playing = False
        self.song_selected = ''
        self.load_app_settings()
        self.configure_window()
        self.build_ui()
        self.preload_all_songs()
        self.refresh_bells()
        self.refresh_song_buttons()
        self.refresh_bell_buttons()
        self.update_status()
        self.tick()

    @staticmethod
    def list_files(folder):
        try: return sorted(n for n in os.listdir(folder) if os.path.isfile(os.path.join(folder,n)))
        except OSError: return []

    def read_bells(self):
        bells=[]
        try:
            with open(TIMES_FILE,'r',encoding='utf-8-sig') as f: lines=f.read().splitlines()
            i=2
            while i < len(lines):
                if not lines[i].strip(): i+=1; continue
                if i+2 >= len(lines): break
                time=lines[i].strip(); audio=lines[i+1].strip(); reason=lines[i+2].strip(); i+=3
                if len(time)==5 and time[2]==':' and audio in self.list_files(AUDIO_DIR) and reason:
                    bells.append({'time':time,'audio':audio,'reason':reason})
        except (OSError,UnicodeError): pass
        return bells

    def read_disabled(self):
        try:
            with open(DAYS_FILE,'r',encoding='utf-8-sig') as f: lines=f.read().splitlines()
            return [d for d in DAYS if d in [x.strip() for x in lines]]
        except (OSError,UnicodeError): return []

    def load_app_settings(self):
        try:
            with open(APP_FILE,'r',encoding='utf-8-sig') as f: self.song_selected=json.load(f).get('selectedSong','')
        except Exception:self.song_selected=''

    def save_app_settings(self):
        try:
            os.makedirs(SETTINGS,exist_ok=True)
            with open(APP_FILE,'w',encoding='utf-8') as f: json.dump({'selectedSong':self.song_selected},f,ensure_ascii=False,indent=2)
        except OSError:pass

    def save_settings(self):
        os.makedirs(SETTINGS,exist_ok=True)
        lines=['BELL TIMINGS','============']
        for b in sorted(self.bells,key=lambda x:x['time']): lines += ['',b['time'],b['audio'],b['reason']]
        with open(TIMES_FILE,'w',encoding='utf-8',newline='\n') as f: f.write('\n'.join(lines)+'\n')
        days=['DAYS OF THE WEEK TO DISSABLED BELL','==================================']+[d for d in DAYS if d in self.disabled_days]
        with open(DAYS_FILE,'w',encoding='utf-8',newline='\n') as f: f.write('\n'.join(days)+'\n')
        self.save_app_settings()

    def configure_window(self):
        self.root.title('Muhyiddin School Bell Manager')
        self.root.geometry('1180x900'); self.root.minsize(800,650); self.root.configure(bg='#F6F7F9')
        try:
            raw_logo=tk.PhotoImage(file=os.path.join(IMG_DIR,'Muhyiddin_Bell_Logo.png'))
            factor=max(1,(raw_logo.width()+259)//260)
            self.logo=raw_logo.subsample(factor,factor)
            self.app_icon=tk.PhotoImage(file=os.path.join(IMG_DIR,'Muhyiddin_Bell_Icon.png'))
            self.root.iconphoto(True,self.app_icon)
        except Exception: self.logo=None
        self.root.protocol('WM_DELETE_WINDOW',self.close)

    def build_ui(self):
        style=ttk.Style(); style.theme_use('clam')
        style.configure('TFrame',background='#F6F7F9');style.configure('Card.TFrame',background='white')
        style.configure('TLabel',background='#F6F7F9',foreground='#24262C',font=('Segoe UI',10))
        style.configure('Card.TLabel',background='white',foreground='#24262C',font=('Segoe UI',10))
        style.configure('Title.TLabel',background='white',font=('Segoe UI',14,'bold'))
        style.configure('Treeview',background='white',fieldbackground='white',rowheight=36,font=('Segoe UI',10),borderwidth=0)
        style.configure('Treeview.Heading',background='#F7F7F8',foreground='#60636B',font=('Segoe UI',9,'bold'),relief='flat')
        style.map('Treeview',background=[('selected','#F8EEEE')],foreground=[('selected','#24262C')])
        header=ttk.Frame(self.root,style='Card.TFrame',padding=(24,8));header.pack(fill='x')
        if self.logo:
            logo=ttk.Label(header,image=self.logo,style='Card.TLabel');logo.pack(side='left')
        self.settings_button=RoundedButton(header,'⚙  Settings',self.show_settings,soft=True,height=38);self.settings_button.pack(side='right',padx=(15,0))
        clock_box=ttk.Frame(header,style='Card.TFrame');clock_box.pack(side='right',anchor='center')
        self.clock_label=ttk.Label(clock_box,text='',style='Card.TLabel',foreground=ACCENT,font=('Segoe UI',22,'bold'));self.clock_label.pack(anchor='e')
        self.date_label=ttk.Label(clock_box,text='',style='Card.TLabel',foreground='#656870',font=('Segoe UI',10));self.date_label.pack(anchor='e')
        main=ttk.Frame(self.root,padding=(28,22,28,18));main.pack(fill='both',expand=True)
        intro=ttk.Frame(main);intro.pack(fill='x',pady=(0,18))
        ttk.Label(intro,text='Good day, school.',font=('Segoe UI',24,'bold')).pack(side='left',anchor='w')
        self.status_label=ttk.Label(intro,text='',padding=(12,8),font=('Segoe UI',9,'bold'));self.status_label.pack(side='right',anchor='center')
        body=ttk.Frame(main);body.pack(fill='both',expand=True)
        body.columnconfigure(0,weight=7);body.columnconfigure(1,weight=4);body.rowconfigure(0,weight=1)
        left=ttk.Frame(body,style='Card.TFrame',padding=18);left.grid(row=0,column=0,sticky='nsew',padx=(0,12))
        right=ttk.Frame(body);right.grid(row=0,column=1,sticky='nsew');right.columnconfigure(0,weight=1);right.rowconfigure(0,weight=1);right.rowconfigure(1,weight=1)
        top=ttk.Frame(left,style='Card.TFrame');top.pack(fill='x',pady=(0,12))
        titles=ttk.Frame(top,style='Card.TFrame');titles.pack(side='left',fill='x',expand=True)
        ttk.Label(titles,text='Today’s bells',style='Title.TLabel').pack(anchor='w')
        self.summary=ttk.Label(titles,text='',style='Card.TLabel',foreground='#777B84');self.summary.pack(anchor='w',pady=(3,0))
        self.add_button=RoundedButton(top,'＋  Add bell',self.add_bell,height=40);self.add_button.pack(side='right')
        table_wrap=ttk.Frame(left,style='Card.TFrame');table_wrap.pack(fill='both',expand=True)
        self.table=ttk.Treeview(table_wrap,columns=('time','reason','audio'),show='headings',selectmode='browse')
        for col,title,width in [('time','TIME',86),('reason','REASON',240),('audio','AUDIO',150)]:
            self.table.heading(col,text=title);self.table.column(col,width=width,anchor='w',stretch=col!='time')
        self.table.grid(row=0,column=0,sticky='nsew');scroll=ttk.Scrollbar(table_wrap,orient='vertical',command=self.table.yview);scroll.grid(row=0,column=1,sticky='ns');self.table.configure(yscrollcommand=scroll.set);table_wrap.rowconfigure(0,weight=1);table_wrap.columnconfigure(0,weight=1)
        self.table.bind('<Double-1>',lambda e:self.play_selected_bell())
        row_actions=ttk.Frame(left,style='Card.TFrame');row_actions.pack(fill='x',pady=(12,0))
        self.play_bell_btn=self.make_button(row_actions,'▶  Play selected bell',self.play_selected_bell,soft=True);self.play_bell_btn.pack(side='left')
        self.remove_bell_btn=self.make_button(row_actions,'DELETE',self.remove_selected,soft=True);self.remove_bell_btn.pack(side='left',padx=(8,0));self.remove_bell_btn.configure(state='disabled')
        self.table.bind('<<TreeviewSelect>>',lambda e:self.update_remove_bell_button())
        self.now_playing=ttk.Label(left,text='Ready',style='Card.TLabel',foreground='#777B84');self.now_playing.pack(anchor='w',pady=(10,0))

        song=self.card(right,'School songs','All songs are loaded when the app starts',expand=True)
        song_actions=ttk.Frame(song,style='Card.TFrame');song_actions.pack(fill='x',pady=(11,5))
        self.add_song_btn=self.make_button(song_actions,'＋ Add song',self.add_song,soft=True);self.add_song_btn.pack(side='left')
        self.song_rows=self.scroll_rows(song,height=230)
        self.song_rows.bind('<Configure>',lambda e:self.wrap_row_buttons(e,self.song_text_buttons))
        song_info=ttk.Frame(song,style='Card.TFrame');song_info.pack(fill='x',pady=(8,0))
        self.song_state=ttk.Label(song_info,text='Ready to play',style='Card.TLabel',foreground='#777B84');self.song_state.pack(side='left')
        self.remaining=ttk.Label(song_info,text='--:--',style='Card.TLabel',foreground='#777B84');self.remaining.pack(side='right')
        self.progress=ttk.Progressbar(song,mode='determinate',maximum=100);self.progress.pack(fill='x',pady=(8,0))

        manual=self.card(right,'Manual bell controls','Available even on disabled days',expand=True)
        bell_actions=ttk.Frame(manual,style='Card.TFrame');bell_actions.pack(fill='x',pady=(11,5))
        self.add_bell_audio_btn=self.make_button(bell_actions,'＋ Add bell audio',self.add_bell_audio,soft=True);self.add_bell_audio_btn.pack(side='left')
        self.bell_rows=self.scroll_rows(manual,height=185)
        self.bell_rows.bind('<Configure>',lambda e:self.wrap_row_buttons(e,self.bell_text_buttons))
        footer=tk.Frame(self.root,bg='white',pady=7);footer.pack(fill='x',side='bottom')
        tk.Label(footer,text='Developed by saaiqSAS',bg='white',fg='#4B4D53',font=('Segoe UI',10,'bold')).pack(side='left',expand=True,anchor='e',padx=(0,6))
        tk.Label(footer,text='·  assisted by Codex',bg='white',fg='#92939A',font=('Segoe UI',8)).pack(side='left',expand=True,anchor='w',padx=(0,4))

    def scroll_rows(self,parent,height):
        shell=ttk.Frame(parent,style='Card.TFrame');shell.pack(fill='both',expand=True)
        canvas=tk.Canvas(shell,height=height,background='white',highlightthickness=0,borderwidth=0)
        scroll=ttk.Scrollbar(shell,orient='vertical',command=canvas.yview)
        inner=ttk.Frame(canvas,style='Card.TFrame')
        window=canvas.create_window((0,0),window=inner,anchor='nw')
        inner.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda e:canvas.itemconfigure(window,width=e.width))
        canvas.configure(yscrollcommand=scroll.set);canvas.pack(side='left',fill='both',expand=True)
        scroll.pack(side='right',fill='y')
        return inner

    @staticmethod
    def make_button(parent,text,command,soft=False):
        return RoundedButton(parent,text,command,soft=soft,height=38)

    @staticmethod
    def make_remove_button(parent,command):
        return RoundedButton(parent,'×',command,soft=True,width=28,height=28,font_size=10,circle=True)

    @staticmethod
    def wrap_row_buttons(event,buttons):
        wrap=max(155,event.width-62)
        for button in buttons:
            try:button.configure(wraplength=wrap)
            except tk.TclError:pass

    @staticmethod
    def card(parent,title,subtitle,expand=False):
        frame=ttk.Frame(parent,style='Card.TFrame',padding=16);frame.pack(fill='both' if expand else 'x',expand=expand,pady=(0,14))
        ttk.Label(frame,text=title,style='Title.TLabel').pack(anchor='w')
        ttk.Label(frame,text=subtitle,style='Card.TLabel',foreground='#777B84',font=('Segoe UI',8)).pack(anchor='w',pady=(4,0))
        return frame

    def refresh_bells(self):
        for item in self.table.get_children():self.table.delete(item)
        for index,b in sorted(enumerate(self.bells),key=lambda x:x[1]['time']):
            self.table.insert('', 'end', iid=str(index), values=(b['time'],b['reason'],b['audio']))
        self.update_remove_bell_button()
        self.summary.configure(text='%d scheduled bell%s'%(len(self.bells),'' if len(self.bells)==1 else 's'))

    def add_bell(self):
        dlg=tk.Toplevel(self.root);dlg.title('Add a bell');dlg.configure(bg='white');dlg.transient(self.root);dlg.grab_set();dlg.resizable(False,False)
        box=ttk.Frame(dlg,padding=22,style='Card.TFrame');box.pack(fill='both',expand=True)
        ttk.Label(box,text='Add a bell',style='Title.TLabel').grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,14))
        ttk.Label(box,text='Bell time',style='Card.TLabel').grid(row=1,column=0,sticky='w',pady=5)
        time_var=tk.StringVar(value='08:00');time_entry=ttk.Entry(box,textvariable=time_var,width=16);time_entry.grid(row=1,column=1,sticky='ew',pady=5)
        ttk.Label(box,text='Bell audio',style='Card.TLabel').grid(row=2,column=0,sticky='w',pady=5)
        audio_var=tk.StringVar(value=self.bell_files[0] if self.bell_files else '');audio_combo=ttk.Combobox(box,textvariable=audio_var,values=self.bell_files,state='readonly',width=28);audio_combo.grid(row=2,column=1,sticky='ew',pady=5)
        ttk.Label(box,text='Reason',style='Card.TLabel').grid(row=3,column=0,sticky='w',pady=5)
        reason_var=tk.StringVar();reason_entry=ttk.Entry(box,textvariable=reason_var,width=32);reason_entry.grid(row=3,column=1,sticky='ew',pady=5)
        def save():
            try: datetime.datetime.strptime(time_var.get(),'%H:%M')
            except ValueError: messagebox.showerror('Invalid time','Enter a valid 24-hour time, such as 08:00.',parent=dlg);return
            if not audio_var.get() or not reason_var.get().strip():messagebox.showerror('Missing details','Choose an audio file and enter the reason.',parent=dlg);return
            self.bells.append({'time':time_var.get(),'audio':audio_var.get(),'reason':reason_var.get().strip()});self.save_settings();self.refresh_bells();dlg.destroy()
        self.make_button(box,'Add bell',save).grid(row=4,column=0,columnspan=2,sticky='e',pady=(15,0));box.columnconfigure(1,weight=1);time_entry.focus_set()

    def update_remove_bell_button(self):
        sel=self.table.selection()
        self.remove_bell_btn.configure(state='normal' if sel else 'disabled')

    def remove_selected(self):
        sel=self.table.selection()
        if not sel:return
        index=int(sel[0])
        del self.bells[index];self.save_settings();self.refresh_bells()

    def play_selected_bell(self):
        sel=self.table.selection()
        if sel:self.play_bell(self.bells[int(sel[0])]['audio'])

    def play_bell(self,audio):
        path=os.path.join(AUDIO_DIR,audio)
        try:
            self.mci.open(path,'bell');self.mci.call('play bell');self.now_playing.configure(text='Playing bell: '+audio)
        except Exception as e:messagebox.showerror('Bell audio error',str(e),parent=self.root)

    def ensure_ffmpeg(self):
        if self._ffmpeg_checked and os.path.isfile(FFMPEG):return
        os.makedirs(FFMPEG_DIR,exist_ok=True)
        current='';version_file=None
        try:
            with open(FFMPEG_VERSION_FILE,'r',encoding='utf-8') as f:current=f.read().strip()
        except OSError:pass
        try:
            request=urllib.request.Request(FFMPEG_VERSION_URL,headers={'User-Agent':'Muhyiddin-School-Bell-Manager'})
            with urllib.request.urlopen(request,timeout=20) as response:latest=response.read(200).decode('utf-8','replace').strip()
        except Exception as e:
            if os.path.isfile(FFMPEG):self._ffmpeg_checked=True;return
            raise RuntimeError('Internet access is needed to download FFmpeg for MP3/other compressed audio. '+str(e))
        if not latest:latest='latest'
        if os.path.isfile(FFMPEG) and current==latest:
            self._ffmpeg_checked=True;return
        self.song_state.configure(text='Downloading/updating FFmpeg '+latest+'…')
        self.root.update_idletasks()
        archive=tempfile.NamedTemporaryFile(prefix='muhyiddin-ffmpeg-',suffix='.zip',delete=False);archive_path=archive.name;archive.close()
        install_path=FFMPEG+'.new'
        try:
            request=urllib.request.Request(FFMPEG_SHA256_URL,headers={'User-Agent':'Muhyiddin-School-Bell-Manager'})
            with urllib.request.urlopen(request,timeout=30) as response:expected=response.read(256).decode('ascii','replace').strip().split()[0].lower()
            digest=hashlib.sha256();received=0
            request=urllib.request.Request(FFMPEG_ZIP_URL,headers={'User-Agent':'Muhyiddin-School-Bell-Manager'})
            with urllib.request.urlopen(request,timeout=60) as response, open(archive_path,'wb') as output:
                total=int(response.headers.get('Content-Length') or 0)
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk:break
                    output.write(chunk);digest.update(chunk);received+=len(chunk)
                    if received%(8*1024*1024)<1024*1024:
                        size='%.0f/%.0f MB'%(received/1048576,total/1048576) if total else '%.0f MB'%(received/1048576)
                        self.song_state.configure(text='Downloading FFmpeg '+size+'…');self.root.update_idletasks()
            if digest.hexdigest().lower()!=expected:raise RuntimeError('The FFmpeg download checksum did not match; the file was discarded.')
            with zipfile.ZipFile(archive_path) as package:
                candidates=[n for n in package.namelist() if n.lower().endswith('/bin/ffmpeg.exe')]
                if not candidates:raise RuntimeError('The downloaded FFmpeg archive did not contain ffmpeg.exe.')
                with package.open(candidates[0]) as source,open(install_path,'wb') as output:shutil.copyfileobj(source,output)
            os.replace(install_path,FFMPEG)
            with open(FFMPEG_VERSION_FILE,'w',encoding='utf-8') as f:f.write(latest+'\n')
            self._ffmpeg_checked=True
        finally:
            for path in (archive_path,install_path):
                try:os.remove(path)
                except OSError:pass

    def decode_song(self,name):
        source=os.path.join(SONG_DIR,name);temp_path=None;playback=source
        if os.path.splitext(name)[1].lower()!='.wav':
            self.ensure_ffmpeg()
            fd,temp_path=tempfile.mkstemp(prefix='muhyiddin-song-',suffix='.wav');os.close(fd)
            proc=subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-y','-i',source,'-vn','-ac','2','-ar','44100','-c:a','pcm_s16le',temp_path],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if proc.returncode:
                try:os.remove(temp_path)
                except OSError:pass
                raise RuntimeError(proc.stderr.decode('utf-8','replace')[-1000:] or 'Could not decode song.')
            playback=temp_path
        with open(playback,'rb') as f:data=f.read()
        try:
            with wave.open(playback,'rb') as w:length=int(1000.0*w.getnframes()/w.getframerate())
        except Exception:length=0
        return {'path':playback,'temp':temp_path,'data':data,'length':length}

    def preload_all_songs(self):
        failures=[]
        for name in self.song_files:
            try:self.song_cache[name]=self.decode_song(name)
            except Exception as e:failures.append('%s: %s'%(name,e))
        self.song_state.configure(text='Ready to play' if not failures else 'Some songs need attention')
        if failures:
            self.root.after(350,lambda:messagebox.showwarning('Some songs could not be loaded','\n'.join(failures),parent=self.root))

    def refresh_song_buttons(self):
        for child in self.song_rows.winfo_children():child.destroy()
        self.song_text_buttons=[];self.song_files=self.list_files(SONG_DIR)
        for name in self.song_files:
            row=ttk.Frame(self.song_rows,style='Card.TFrame');row.pack(fill='x',pady=3)
            active=name==self.current_song and self.song_playing
            label=('❚❚  ' if active else '▶  ')+name
            play=self.make_button(row,label,lambda n=name:self.toggle_song(n),soft=not active)
            play.configure(wraplength=500,justify='left',anchor='w');play.pack(side='left',fill='x',expand=True)
            self.song_text_buttons.append(play)
            if name in PROTECTED_SONGS:
                ttk.Label(row,text='🔒',style='Card.TLabel',foreground='#8C7070',padding=(6,3)).pack(side='right')
            else:self.make_remove_button(row,lambda n=name:self.remove_song(n)).pack(side='right',padx=(5,0))

    def refresh_bell_buttons(self):
        for child in self.bell_rows.winfo_children():child.destroy()
        self.bell_text_buttons=[];self.bell_files=self.list_files(AUDIO_DIR)
        for name in self.bell_files:
            row=ttk.Frame(self.bell_rows,style='Card.TFrame');row.pack(fill='x',pady=3)
            play=self.make_button(row,'▶  '+name,lambda n=name:self.play_bell(n),soft=True)
            play.configure(wraplength=500,justify='left',anchor='w');play.pack(side='left',fill='x',expand=True)
            self.bell_text_buttons.append(play)
            if name in PROTECTED_BELL_AUDIO:ttk.Label(row,text='🔒',style='Card.TLabel',foreground='#8C7070',padding=(6,3)).pack(side='right')
            else:self.make_remove_button(row,lambda n=name:self.remove_bell_audio(n)).pack(side='right',padx=(5,0))

    def add_song(self):
        path=filedialog.askopenfilename(parent=self.root,title='Add a song',filetypes=[('Songs','*.wav *.mp3 *.mp4 *.m4a *.wma *.ogg'),('All files','*.*')])
        if not path:return
        if os.path.splitext(path)[1].lower() not in ('.wav','.mp3','.mp4','.m4a','.wma','.ogg'):
            messagebox.showerror('Unsupported file','Choose a WAV, MP3, MP4, M4A, WMA, or OGG file.',parent=self.root);return
        os.makedirs(SONG_DIR,exist_ok=True);name=os.path.basename(path);dest=os.path.join(SONG_DIR,name)
        if name in PROTECTED_SONGS and os.path.exists(dest):
            messagebox.showinfo('Default song','This original Gaumee Salaam song is protected and cannot be replaced.',parent=self.root);return
        if os.path.exists(dest) and not messagebox.askyesno('Replace song','Replace the existing song file?',parent=self.root):return
        if name==self.current_song:
            self.mci.close('school_song');self.current_song=None;self.song_playing=False;self.song_loaded=False
        if name in self.song_cache:self.discard_song_cache(name)
        try:
            shutil.copy2(path,dest);self.song_files=self.list_files(SONG_DIR);self.song_cache[name]=self.decode_song(name);self.refresh_song_buttons()
            self.song_state.configure(text='Song added and loaded');messagebox.showinfo('Song added','The song was copied into Music_And_Songs and loaded into memory.',parent=self.root)
        except Exception as e:messagebox.showerror('Could not add song',str(e),parent=self.root);self.refresh_song_buttons()

    def discard_song_cache(self,name):
        data=self.song_cache.pop(name,None)
        if data and data.get('temp'):
            try:os.remove(data['temp'])
            except OSError:pass

    def remove_song(self,name):
        if name in PROTECTED_SONGS:
            messagebox.showinfo('Default song','This original Gaumee Salaam song is protected and cannot be removed.',parent=self.root);return
        if not messagebox.askyesno('Remove song','Remove "%s" from Music_And_Songs?'%name,parent=self.root):return
        if name==self.current_song:
            self.mci.close('school_song');self.current_song=None;self.song_playing=False;self.song_paused=False;self.progress['value']=0;self.remaining.configure(text='--:--');self.song_state.configure(text='Ready to play')
        self.discard_song_cache(name)
        if self.song_selected==name:self.song_selected='';self.save_app_settings()
        try:os.remove(os.path.join(SONG_DIR,name))
        except OSError as e:messagebox.showerror('Could not remove song',str(e),parent=self.root);return
        self.song_files=self.list_files(SONG_DIR);self.refresh_song_buttons()

    def add_bell_audio(self):
        path=filedialog.askopenfilename(parent=self.root,title='Add bell audio',filetypes=[('Audio','*.wav *.mp3 *.mp4 *.m4a *.wma *.ogg'),('All files','*.*')])
        if not path:return
        if os.path.splitext(path)[1].lower() not in ('.wav','.mp3','.mp4','.m4a','.wma','.ogg'):
            messagebox.showerror('Unsupported file','Choose an audio file in WAV, MP3, MP4, M4A, WMA, or OGG format.',parent=self.root);return
        os.makedirs(AUDIO_DIR,exist_ok=True);name=os.path.basename(path);dest=os.path.join(AUDIO_DIR,name)
        if os.path.exists(dest):messagebox.showerror('Already exists','A bell audio file with this name already exists.',parent=self.root);return
        try:shutil.copy2(path,dest);self.bell_files=self.list_files(AUDIO_DIR);self.refresh_bell_buttons();messagebox.showinfo('Bell audio added','Copied to Bells_Audios.',parent=self.root)
        except OSError as e:messagebox.showerror('Could not add bell audio',str(e),parent=self.root)

    def remove_bell_audio(self,name):
        if name in PROTECTED_BELL_AUDIO:
            messagebox.showinfo('Default bell audio','This audio is used by protected default bells and cannot be removed.',parent=self.root);return
        refs=sum(1 for b in self.bells if b['audio']==name)
        prompt='Remove "%s" from Bells_Audios?'%name
        if refs:prompt+='\n\nIt is used by %d scheduled bell(s), which will also be removed.'%refs
        if not messagebox.askyesno('Remove bell audio',prompt,parent=self.root):return
        self.mci.close('bell')
        if self.bell_temp:
            try:os.remove(self.bell_temp)
            except OSError:pass
            self.bell_temp=None
        try:os.remove(os.path.join(AUDIO_DIR,name))
        except OSError as e:messagebox.showerror('Could not remove bell audio',str(e),parent=self.root);return
        self.bells=[b for b in self.bells if b['audio']!=name];self.bell_files=self.list_files(AUDIO_DIR);self.save_settings();self.refresh_bells();self.refresh_bell_buttons()

    def play_bell(self,audio):
        path=os.path.join(AUDIO_DIR,audio)
        try:
            self.mci.close('bell')
            if self.bell_temp:
                try:os.remove(self.bell_temp)
                except OSError:pass
                self.bell_temp=None
            if os.path.splitext(audio)[1].lower()!='.wav':
                self.ensure_ffmpeg()
                fd,self.bell_temp=tempfile.mkstemp(prefix='muhyiddin-bell-',suffix='.wav');os.close(fd)
                proc=subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-y','-i',path,'-vn','-ac','2','-ar','44100','-c:a','pcm_s16le',self.bell_temp],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if proc.returncode:raise RuntimeError(proc.stderr.decode('utf-8','replace')[-1000:] or 'Could not decode bell audio.')
                path=self.bell_temp
            self.mci.open(path,'bell');self.mci.call('play bell');self.now_playing.configure(text='Playing bell: '+audio)
        except Exception as e:messagebox.showerror('Bell audio error',str(e),parent=self.root)

    def play_song(self,name):
        if name not in self.song_cache:
            try:self.song_cache[name]=self.decode_song(name)
            except Exception as e:messagebox.showerror('Song load error',str(e),parent=self.root);return
        try:
            self.mci.close('school_song');self.current_song=None;self.song_playing=False;self.song_loaded=False;self.song_paused=False;self.progress['value']=0;self.remaining.configure(text='--:--')
            track=self.song_cache[name]
            self.mci.open(track['path'],'school_song');self.mci.call('play school_song')
            self.current_song=name;self.song_length=track['length'] or self.mci.status('school_song','length');self.song_loaded=True;self.song_playing=True;self.song_paused=False;self.song_selected=name;self.save_app_settings()
            self.song_state.configure(text='Playing: '+name);self.refresh_song_buttons();self.update_song_progress()
        except Exception as e:messagebox.showerror('Playback error',str(e),parent=self.root)

    def toggle_song(self,name):
        if name!=self.current_song or not self.song_playing:
            self.play_song(name);return
        try:
            self.mci.call('pause school_song');self.song_playing=False;self.song_paused=True;self.song_state.configure(text='Paused: '+name);self.refresh_song_buttons()
        except Exception as e:messagebox.showerror('Playback error',str(e),parent=self.root)

    def update_song_progress(self):
        if not self.current_song or not self.song_loaded:return
        pos=self.mci.status('school_song','position');length=self.song_length or self.mci.status('school_song','length');remaining=max(0,length-pos)
        self.remaining.configure(text='%02d:%02d'%(remaining//60000,(remaining//1000)%60))
        if length:self.progress['value']=min(100,100.0*pos/length)
        if length and pos>=length and self.song_playing:
            self.song_playing=False;self.song_paused=False;self.song_state.configure(text='Song finished');self.refresh_song_buttons()

    def show_settings(self):
        dlg=tk.Toplevel(self.root);dlg.title('Settings');dlg.configure(bg='white');dlg.transient(self.root);dlg.grab_set();dlg.resizable(False,False)
        box=ttk.Frame(dlg,style='Card.TFrame',padding=22);box.pack(fill='both',expand=True)
        ttk.Label(box,text='Disable automatic bells on these days',style='Title.TLabel').pack(anchor='w')
        ttk.Label(box,text='Manual bell controls remain available on disabled days.',style='Card.TLabel',foreground='#777B84').pack(anchor='w',pady=(5,12))
        vars={}
        for day in DAYS:
            v=tk.BooleanVar(value=day in self.disabled_days);vars[day]=v;ttk.Checkbutton(box,text=day,variable=v).pack(anchor='w',pady=2)
        def save():
            self.disabled_days=[d for d in DAYS if vars[d].get()];self.save_settings();self.update_status();dlg.destroy()
        self.make_button(box,'Save settings',save).pack(anchor='e',pady=(14,0))

    def update_status(self):
        day=datetime.datetime.now().strftime('%A');off=day in self.disabled_days
        self.status_label.configure(text='●  Bells disabled today' if off else '●  Bells active',foreground='#A45B20' if off else '#178255',background='#FFF2E8' if off else '#EAF5EF')

    def tick(self):
        now=datetime.datetime.now();self.clock_label.configure(text=now.strftime('%I:%M:%S %p').lstrip('0'));self.date_label.configure(text=now.strftime('%A, %B %d'))
        self.update_status();minute=now.strftime('%Y%m%d%H%M')
        if now.second==0 and minute!=self.last_minute and now.strftime('%A') not in self.disabled_days:
            self.last_minute=minute
            bell=next((b for b in self.bells if b['time']==now.strftime('%H:%M')),None)
            if bell:self.play_bell(bell['audio'])
        self.update_song_progress();self.root.after(250,self.tick)

    def close(self):
        self.mci.close_all()
        if self.bell_temp:
            try:os.remove(self.bell_temp)
            except OSError:pass
        for track in list(self.song_cache.values()):
            if track.get('temp'):
                try:os.remove(track['temp'])
                except OSError:pass
        self.song_cache.clear()
        self.root.destroy()

if __name__=='__main__':
    root=tk.Tk();app=SchoolBellApp(root);root.mainloop()

