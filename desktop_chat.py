"""Native APRS chat view using the same persistent MessageManager as the web."""
import tkinter as tk
from tkinter import ttk
import json
from datetime import datetime

BG = '#101925'
PANEL = '#1a293a'
FG = '#eaf2f9'
MUTED = '#aac1d1'
GREEN = '#35d1b6'

STATES = {
    'queued': ('Čeká na USB', 'Queued for USB'),
    'usb_queued': ('V USB frontě', 'In USB queue'),
    'waiting_ack': ('Čeká na ACK', 'Waiting for ACK'),
    'ack': ('ACK přijato', 'ACK received'),
    'rej': ('Odmítnuto REJ', 'Rejected (REJ)'),
    'failed': ('Bez potvrzení ACK', 'No ACK received'),
    'cancelled': ('Zrušeno', 'Cancelled'),
    'interrupted': ('Přerušeno', 'Interrupted'),
}


class APRSChat(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.active = ''
        self.snapshot = {}
        self.signature = ''
        self.drafts = {}
        self.read_pending = set()
        self.rebuilding = False
        self.overview = tk.StringVar()
        app.label(self, '', '', textvariable=self.overview, fg=GREEN).pack(anchor='w', padx=12, pady=6)
        split = tk.PanedWindow(self, orient='horizontal', bg=BG, sashwidth=6)
        split.pack(fill='both', expand=True, padx=8)
        sidebar = tk.Frame(split, bg=PANEL)
        split.add(sidebar, minsize=220, width=320)
        app.button(sidebar, 'Nová konverzace', 'New conversation', lambda: self.select('')).pack(fill='x', padx=7, pady=7)
        outer, self.conversations = app._tree(sidebar, ('CALL / SSID', 'Nové', 'Poslední zpráva'), (110, 45, 170), height=12)
        outer.pack(fill='both', expand=True)
        self.conversations.bind('<<TreeviewSelect>>', self.on_select)
        right = tk.Frame(split, bg=BG)
        split.add(right, minsize=350, stretch='always')
        self.title = tk.StringVar(value='APRS chat')
        app.label(right, '', '', textvariable=self.title, fg=GREEN).pack(anchor='w', padx=8, pady=5)
        transcript = tk.Frame(right, bg=BG)
        transcript.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(transcript, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(transcript, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.canvas.pack(fill='both', expand=True)
        self.bubbles = tk.Frame(self.canvas, bg=BG)
        self.window = self.canvas.create_window(0, 0, window=self.bubbles, anchor='nw')
        self.canvas.bind('<Configure>', lambda event: self.canvas.itemconfigure(self.window, width=event.width))
        self.bubbles.bind('<Configure>', lambda event: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<MouseWheel>', lambda event: self.canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units'))
        compose = tk.Frame(right, bg=PANEL, padx=10, pady=8)
        compose.pack(fill='x', pady=7)
        fields = tk.Frame(compose, bg=PANEL)
        fields.pack(fill='x')
        app.m_target = app.field(fields, 'Komu (CALL / SSID)', 'To (CALL / SSID)', width=18)
        app.button(fields, 'Otevřít konverzaci', 'Open conversation', lambda: self.select(app.m_target.get())).pack(anchor='w', pady=3)
        app.m_path = app.combo(fields, 'RF cesta', 'RF path', ('DIRECT', 'WIDE1-1', 'WIDE1-1,WIDE2-1'), 'WIDE1-1')
        app.m_body = app.field(compose, 'Text zprávy (ASCII)', 'Message text (ASCII)', width=60)
        line = tk.Frame(compose, bg=PANEL)
        line.pack(fill='x')
        self.counter = tk.StringVar(value='0 / 67')
        app.label(line, '', '', textvariable=self.counter, bg=PANEL, fg=MUTED).pack(side='left')
        app.m_body.trace_add('write', lambda *_: self.counter.set(f'{len(app.m_body.get())} / 67'))
        app.button(line, 'Odeslat přes RF', 'Send over RF', app.send_message, kind='primary').pack(side='right')
        app.label(self, 'ACK potvrzuje příjem stanicí, nikoli přečtení člověkem. Historie se ukládá místně.',
                  'ACK confirms station reception, not that a person read it. History is stored locally.',
                  fg=MUTED, wraplength=950).pack(anchor='w', padx=10, pady=3)

    def on_select(self, _event=None):
        if self.rebuilding:
            return
        selection = self.conversations.selection()
        if selection and selection[0] != self.active:
            self.select(selection[0])

    def select(self, call):
        call = call.strip().upper()
        if call != self.active:
            self.drafts[self.active] = (self.app.m_body.get(), self.app.m_path.get())
            self.active = call
            body, path = self.drafts.get(call, ('', self.app.m_path.get()))
            self.app.m_body.set(body)
            self.app.m_path.set(path)
        self.app.m_target.set(call)
        self.signature = ''
        if self.snapshot:
            self.refresh(self.snapshot, True)

    def refresh(self, snapshot, force=False):
        self.snapshot = snapshot
        app = self.app
        if not self.active and not app.m_body.get():
            self.active = app.m_target.get().strip().upper()
        self.overview.set('RX → ' + ', '.join(snapshot.get('receive_calls', [])) +
                          '   |   ' + app.t('Nepřečtené: ', 'Unread: ') + str(snapshot.get('unread', 0)) +
                          '   |   ACK: ' + str(snapshot['stats']['pending']))
        peers = snapshot.get('conversations', [])
        peer_signature = json.dumps(peers, sort_keys=True)
        if force or getattr(self, 'peer_signature', None) != peer_signature:
            self.peer_signature = peer_signature
            self.rebuilding = True
            try:
                self.conversations.delete(*self.conversations.get_children())
                self.conversations.heading('Nové', text=app.t('Nové', 'New'))
                self.conversations.heading('Poslední zpráva', text=app.t('Poslední zpráva', 'Last message'))
                for peer in peers:
                    self.conversations.insert('', 'end', iid=peer['callsign'], values=(peer['callsign'], peer['unread'] or '', peer['preview']))
                if self.conversations.exists(self.active):
                    self.conversations.selection_set(self.active)
            finally:
                self.rebuilding = False
        self.title.set('APRS · ' + self.active if self.active else app.t('Nová konverzace', 'New conversation'))
        rows = [row for row in snapshot.get('chat_messages', []) if row['peer'] == self.active]
        signature = json.dumps([app.lang, self.active, rows], sort_keys=True)
        if force or signature != self.signature:
            at_bottom = self.canvas.yview()[1] >= .98
            previous = self.canvas.yview()[0]
            changed = not self.signature
            self.signature = signature
            for child in self.bubbles.winfo_children():
                child.destroy()
            if not rows:
                tk.Label(self.bubbles, text=app.t('Zatím žádné zprávy.', 'No messages yet.'), bg=BG, fg=MUTED).pack(pady=30)
            for row in rows:
                outgoing = row['direction'] == 'out'
                color = '#16443f' if outgoing else PANEL
                bubble = tk.Frame(self.bubbles, bg=color, padx=12, pady=8)
                bubble.pack(anchor='e' if outgoing else 'w', padx=12, pady=6)
                def label(value, fg=FG):
                    tk.Label(bubble, text=value, bg=color, fg=fg, justify='left', wraplength=420).pack(anchor='w')
                label(row['sender'] + ' → ' + row['recipient'], GREEN)
                label(row['text'])
                state = app.t(*STATES.get(row.get('status'), ('Přijato', 'Received')))
                label(datetime.fromisoformat(row['at'].replace('Z', '+00:00')).astimezone().strftime('%d.%m.%Y %H:%M:%S') + ' · ' + state, MUTED)
                label((row['path'] or 'DIRECT') + (f" · TX {row['attempts']}/{row['max_attempts']}" if outgoing else ''), MUTED)
                if row.get('last_error'):
                    label(row['last_error'], '#ff9aa6')
                actions = tk.Frame(bubble, bg=color)
                actions.pack(anchor='e', pady=3)
                # Transient widgets must not enter the app's persistent translation registry.
                if not outgoing and row.get('message_id'):
                    for kind in ('ACK', 'REJ'):
                        tk.Button(actions, text=kind, command=lambda r=row, k=kind: self.ack(r, k)).pack(side='left', padx=3)
                if outgoing and row.get('status') in ('queued', 'usb_queued', 'waiting_ack'):
                    tk.Button(actions, text=app.t('Zrušit opakování', 'Cancel retries'),
                              command=lambda r=row: app._act('message_cancel', {'id': r['id']}, quiet=True)).pack()
            self.bubbles.update_idletasks()
            self.canvas.configure(scrollregion=self.canvas.bbox('all'))
            self.canvas.yview_moveto(1 if changed or at_bottom else previous)
        unread = [row['id'] for row in rows if row['direction'] == 'in' and not row['read']]
        if unread and app.service.running and str(app.notebook.select()) == str(app.messages_tab) and app.root.state() != 'iconic':
            key = (self.active, max(unread))
            if key not in self.read_pending:
                self.read_pending.add(key)
                self.after(15000, lambda: self.read_pending.discard(key))
                app._act('message_thread_read', {'callsign': key[0], 'through_id': key[1]}, quiet=True)

    def ack(self, row, kind):
        if self.app._confirm(f'Odeslat {kind} přes RF?', f'Transmit {kind} over RF?'):
            self.app._act('message_ack' if kind == 'ACK' else 'message_rej',
                          {'id': row['id'], 'confirm': True}, quiet=True)
