#!/usr/bin/env python3
"""Tkinter GUI for the P2P Gnutella node."""
import tkinter as tk
from tkinter import scrolledtext, font as tkfont
import threading


class GnutellaGUI:
    """Main GUI window for a Gnutella P2P peer node."""

    BG = '#1e1e2e'
    FG = '#cdd6f4'
    ACCENT = '#89b4fa'
    ACCENT2 = '#a6e3a1'
    WARN = '#f38ba8'
    ENTRY_BG = '#313244'
    BTN_BG = '#45475a'
    FONT_FAMILY = 'Courier'

    def __init__(self, peer):
        self.peer = peer
        self.root = tk.Tk()
        self.root.title(f'P2P Gnutella  —  {peer.peer_id}')
        self.root.configure(bg=self.BG)
        self.root.minsize(640, 480)
        self.root.geometry('720x540')
        self._build_ui()
        # Start background polling
        self.root.after(200, self._poll_results)
        self.root.after(3000, self._refresh_neighbors)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        mono = (self.FONT_FAMILY, 10)
        mono_bold = (self.FONT_FAMILY, 10, 'bold')
        big_bold = (self.FONT_FAMILY, 12, 'bold')
        # configure text tags for coloured result lines (set after widget created)
        self._tags_configured = False

        # ── Header ──────────────────────────────────────────────────────
        hdr = tk.Frame(self.root, bg=self.ACCENT, padx=10, pady=6)
        hdr.pack(fill='x')

        tk.Label(
            hdr,
            text=f'P2P Gnutella  |  Node: {self.peer.peer_id}  |  '
                 f'{self.peer.host}:{self.peer.port}',
            bg=self.ACCENT, fg=self.BG, font=big_bold
        ).pack(side='left')

        words_str = ', '.join(self.peer.word_list) if self.peer.word_list else '(none)'
        tk.Label(
            hdr,
            text=f'Words: {words_str}',
            bg=self.ACCENT, fg=self.BG, font=mono
        ).pack(side='right')

        # ── Search bar ──────────────────────────────────────────────────
        search_frame = tk.Frame(self.root, bg=self.BG, padx=10, pady=8)
        search_frame.pack(fill='x')

        tk.Label(search_frame, text='Search:', bg=self.BG, fg=self.FG,
                 font=mono_bold).pack(side='left', padx=(0, 6))

        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            search_frame, textvariable=self.search_var,
            bg=self.ENTRY_BG, fg=self.FG, insertbackground=self.FG,
            font=mono, relief='flat', bd=4
        )
        self.search_entry.pack(side='left', fill='x', expand=True, padx=(0, 6))
        self.search_entry.bind('<Return>', lambda _e: self._on_search())

        tk.Button(
            search_frame, text='Search', command=self._on_search,
            bg=self.ACCENT, fg=self.BG, font=mono_bold,
            relief='flat', padx=12, cursor='hand2'
        ).pack(side='left')

        # ── Results area ─────────────────────────────────────────────────
        res_frame = tk.Frame(self.root, bg=self.BG, padx=10)
        res_frame.pack(fill='both', expand=True)

        tk.Label(res_frame, text='Results', bg=self.BG, fg=self.ACCENT,
                 font=mono_bold, anchor='w').pack(fill='x')

        self.results_text = scrolledtext.ScrolledText(
            res_frame,
            bg=self.ENTRY_BG, fg=self.ACCENT2,
            font=mono, relief='flat', bd=2,
            state='disabled', wrap='word',
            insertbackground=self.FG
        )
        self.results_text.pack(fill='both', expand=True, pady=(2, 6))

        # ── Neighbors panel ──────────────────────────────────────────────
        nbr_frame = tk.Frame(self.root, bg=self.BG, padx=10, pady=4)
        nbr_frame.pack(fill='x')

        tk.Label(nbr_frame, text='Neighbors:', bg=self.BG, fg=self.ACCENT,
                 font=mono_bold).pack(side='left', padx=(0, 6))

        self.nbr_var = tk.StringVar(value='(discovering...)')
        tk.Label(nbr_frame, textvariable=self.nbr_var, bg=self.BG,
                 fg=self.FG, font=mono).pack(side='left')

        # ── Footer (clear + status) ───────────────────────────────────────
        footer = tk.Frame(self.root, bg=self.BTN_BG, padx=10, pady=4)
        footer.pack(fill='x', side='bottom')

        tk.Button(
            footer, text='Clear Results', command=self._clear_results,
            bg=self.BTN_BG, fg=self.FG, font=mono,
            relief='flat', padx=8, cursor='hand2'
        ).pack(side='left')

        self.status_var = tk.StringVar(value='Ready')
        tk.Label(footer, textvariable=self.status_var, bg=self.BTN_BG,
                 fg=self.FG, font=mono).pack(side='right')

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_search(self):
        keyword = self.search_var.get().strip()
        if not keyword:
            self.status_var.set('Enter a keyword first')
            return
        self.status_var.set(f'Searching for "{keyword}"...')
        # Run search in background thread so GUI stays responsive
        threading.Thread(
            target=self.peer.query_h.search, args=(keyword,), daemon=True
        ).start()

    def _clear_results(self):
        self.results_text.configure(state='normal')
        self.results_text.delete('1.0', tk.END)
        self.results_text.configure(state='disabled')
        self.status_var.set('Results cleared')

    # ------------------------------------------------------------------
    # Background polling
    # ------------------------------------------------------------------

    def _poll_results(self):
        """Drain result queue and append to results text widget."""
        if not self._tags_configured:
            self.results_text.tag_configure('hit',       foreground=self.ACCENT2)
            self.results_text.tag_configure('not_found', foreground=self.WARN)
            self.results_text.tag_configure('error',     foreground='#fab387')
            self._tags_configured = True

        updated = False
        while not self.peer.result_queue.empty():
            try:
                result = self.peer.result_queue.get_nowait()
                self.results_text.configure(state='normal')
                if result.startswith('[NOT FOUND]'):
                    tag = 'not_found'
                    self.status_var.set('No results found')
                elif result.startswith('[ERROR]'):
                    tag = 'error'
                    self.status_var.set('Search error')
                else:
                    tag = 'hit'
                    self.status_var.set('Result received')
                self.results_text.insert(tk.END, result + '\n', tag)
                self.results_text.see(tk.END)
                self.results_text.configure(state='disabled')
                updated = True
            except Exception:
                break
        self.root.after(200, self._poll_results)

    def _refresh_neighbors(self):
        """Update the neighbors label."""
        neighbors = self.peer.get_neighbors()
        if neighbors:
            self.nbr_var.set('  |  '.join(f'{h}:{p}' for h, p in neighbors))
        else:
            self.nbr_var.set('(none yet — waiting for PONG)')
        self.root.after(3000, self._refresh_neighbors)

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def run(self):
        """Start the Tkinter main loop (blocks until window is closed)."""
        self.root.mainloop()
